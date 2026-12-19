"""The same local question answering pipeline powers the CLI and Streamlit."""

import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from ai_response import rephrase_locally
from pnec.knowledge import DEFAULT_DATA, Record, read_records
from pnec.nlp import canonical, clean_text, resolve_follow_up, terms
from pnec.search import Ranking, SearchIndex

MAX_CHARS = 600
GREETING = {
    "hi",
    "hello",
    "hey",
    "salam",
    "aoa",
    "assalamualaikum",
    "assalamu alaikum",
    "assalam o alaikum",
    "good morning",
    "good afternoon",
    "good evening",
    "السلام علیکم",
}
THANKS = {
    "thanks",
    "thank you",
    "thankyou",
    "thnakyou",
    "thnkyou",
    "thx",
    "shukriya",
    "jazakallah",
    "شکریہ",
}
UNSURE = "I couldn't verify that detail in the PNEC records. Try a more specific question or check with the relevant office."
# These requests frequently match a *different* policy or service. Require actual
# supporting words in the selected row, even when the surrounding topic matches.
SPECIFICS = set(
    terms(
        canonical("""
wifi internet password pool swimming laptop parking printer printing robotics drone
pizza gluten vegan menu prices football tracking deadline vacancy
discount cutoff closing-merit gpa cgpa midterm timetable duration teacher passing refund refunds
pet laundry air-conditioning merit-scholarship internship weather president
wifi-credentials syllabus faculty salary salaries pharmacy medicine law architecture
dental chemical civil software aerospace electrical mechanical ticket
""")
    )
) - set(
    terms(
        canonical("admission merit fee transport hours results engineering scholarship cafeteria")
    )
)
# A question can contain duplicates or be phrased with polite filler.
BARE_FACETS = {"hour", "phone", "email", "locat", "fee", "contact", "rout", "elig", "deadlin"}
MULTI = re.compile(
    r"\s+(?:and|also|aur|&)\s+(?=(?:when|where|what|who|how|is |does |can |its |their |hours?\b|timings?\b|phone\b|email\b|contact\b|location\b|address\b|hostel\b|library\b|transport\b|bus\b|admission\b|scholarship\b))|[?؟;]\s*(?=\S)",
    re.I,
)


@dataclass(frozen=True)
class Reply:
    text: str
    status: str
    topic: str = ""
    sources: tuple[Record, ...] = ()
    suggestions: tuple[str, ...] = ()
    rankings: tuple[Ranking, ...] = ()
    generated: bool = False
    notice: str = ""

    def history_entry(self):
        return {
            "role": "assistant",
            "content": self.text,
            "topic": self.topic,
            "status": self.status,
        }


def record_words(record):
    return set(canonical(" ".join((*record.variants, record.answer))))


def supported(ranking):
    h = ranking.hits[0]
    if h.exact:
        return True
    query = set(ranking.tokens)
    words = record_words(h.record)
    available = set(terms(words))
    raw = set(clean_text(ranking.query).split())
    if (
        "who" in raw
        and raw & {"teaches", "teach", "taught", "teaching"}
        and "teach" not in available
    ):
        return False
    if query.intersection({"head", "lost"}) - available:
        return False
    if raw & {"predict", "chances", "odds", "guarantee", "guaranteed"} and raw & {
        "admission",
        "selection",
        "admitted",
        "selected",
        "seat",
    }:
        return False
    if raw & {"names", "roster", "rolls", "cnics", "addresses"} and raw & {
        "students",
        "student",
        "residents",
        "hostel",
        "class",
        "personal",
    }:
        return False
    if raw & {"today", "tonight", "now", "live", "current"} and raw & {
        "menu",
        "result",
        "results",
        "status",
        "roster",
        "winners",
    }:
        return False
    if (
        "number of" in ranking.query
        and "phone" in query
        and raw & {"total", "students", "seats", "departments"}
    ):
        return False
    if raw & {"students", "applicants", "classmates"} and raw & {
        "best",
        "top",
        "ranked",
        "highest",
    }:
        return False
    if raw & {"assigned", "allotted", "allocated", "approved"} and raw & {"i", "my", "me"}:
        return False
    # A penalty or time limit for one service gives no evidence for another.
    if "fine" in query and (
        "fine" not in available or (ranking.topic and h.record.topic and not h.topic_match)
    ):
        return False
    if (
        "tuit" in query
        and "tuit" not in available
        and h.record.topic not in {"tuition", "financial aid"}
    ):
        return False
    if query.intersection(SPECIFICS) - available:
        return False
    if {"closing", "merit"} <= raw:
        return False
    if {"merit", "based"} <= raw and "scholarship" in raw and "merit" not in words:
        return False
    if query & {"phone", "email", "contact"} and not (words & {"phone", "email", "contact"}):
        return False
    if "email" in query and "@" not in h.record.answer and "email" not in words:
        return False
    if (
        "hour" in query
        and "hours" not in words
        and not (raw & {"registration", "admission", "admissions", "application", "applications"})
    ):
        return False
    if (
        "locat" in query
        and "location" not in words
        and not (
            raw
            & {
                "apply",
                "get",
                "eat",
                "study",
                "buy",
                "contact",
                "download",
                "check",
                "send",
                "submit",
                "request",
                "register",
                "access",
            }
        )
    ):
        return False
    if "elig" in query and "elig" not in available and "mark" not in available:
        return False
    if (
        "fee" in query
        and "fee" not in available
        and not (available & {"tuit", "fine", "pay", "charg", "cost"})
    ):
        return False
    if h.cross >= 0.90 and h.semantic >= 0.50 and h.score >= 0.36:
        return True
    if not query or h.score < 0.43:
        return False
    if h.overlap == 0:
        return h.semantic >= 0.68 and h.cross >= 0.52
    # A paraphrase can share very few terms. Require both neural evidence
    # and a clear lead over the next topic before relaxing lexical coverage.
    margin = h.score - ranking.hits[1].score if len(ranking.hits) > 1 else h.score
    if h.semantic >= 0.71 and h.cross > 0.32 and margin > 0.14:
        return True
    if h.coverage < 0.34 and h.cross < 0.62 and h.semantic < 0.78:
        return False
    if (
        h.overlap == 1
        and h.score < 0.65
        and len(query) > 1
        and h.semantic < 0.66
        and h.cross < 0.45
        and h.coverage < 0.66
    ):
        return False
    if (
        ranking.topic
        and not h.topic_match
        and h.record.topic
        and not (query & available - set(terms(ranking.topic.split())))
    ):
        return False
    return True


class Assistant:
    def __init__(self, path=DEFAULT_DATA, neural=True):
        self.index = SearchIndex(read_records(path), neural=neural)
        self.records = self.index.records

    def related(self, topic, skip=(), limit=3):
        return tuple(
            self.records[i].question
            for i in self.index.topics.get(topic, [])
            if self.records[i].id not in skip
        )[:limit]

    def _single(self, question, history, local_model):
        revised, _ = self.index.spelling.correct(question)
        # A known, self-contained question must survive a change of subject.
        expanded = revised if revised in self.index.exact else resolve_follow_up(revised, history)
        prefix = expanded[: -len(revised)] if revised else ""
        # Rank the original surface text so spelling changes remain explainable.
        r = self.index.rank(prefix + question)
        h = r.hits[0]
        topic = r.topic or h.record.topic
        suggestions = tuple(hit.record.question for hit in r.hits[:3])
        raw = set(clean_text(r.query).split())
        bare = set(r.tokens)
        if not h.exact:
            if (
                bare
                and bare <= BARE_FACETS
                and not (raw & {"nust", "pnec", "campus", "college", "university"})
            ):
                return Reply(
                    "Which office or service do you mean? For example, the library, hostels or admissions.",
                    "clarify",
                    suggestions=suggestions,
                    rankings=(r,),
                )
            if (
                r.topic
                and bare <= set(terms(r.topic.split()))
                and len(self.index.topics.get(r.topic, ())) > 1
                and len(raw) <= 3
                and not (raw & {"any", "offer", "offered", "have", "buy", "work", "available"})
                and "study" not in raw
            ):
                return Reply(
                    f"What would you like to know about {r.topic}? Choose a question or ask in your own words.",
                    "clarify",
                    r.topic,
                    suggestions=self.related(r.topic),
                    rankings=(r,),
                )
            if not supported(r):
                return Reply(
                    UNSURE,
                    "unknown",
                    suggestions=suggestions if h.score > 0.40 else (),
                    rankings=(r,),
                )
            if (
                len(r.hits) > 1
                and h.score - r.hits[1].score < 0.033
                and h.score < 0.62
                and h.cross < 0.85
                and r.hits[1].record.topic != h.record.topic
            ):
                return Reply(
                    "I see a few possible matches. Which question is closest?",
                    "clarify",
                    suggestions=suggestions,
                    rankings=(r,),
                )
        answer = h.record.answer
        generated = False
        notice = ""
        if local_model:
            answer, generated = rephrase_locally(question, answer, local_model)
            if not generated:
                notice = "Using the source answer. No verified change from local rewriting."
        if h.record.caution:
            answer = f"{h.record.caution}\n\nRecord {h.record.id} · {answer}"
        return Reply(
            answer,
            "answered",
            h.record.topic or topic,
            (h.record,),
            self.related(h.record.topic, {h.record.id}, 2),
            (r,),
            generated,
            notice,
        )

    def ask(self, question, history=None, local_model=None):
        if not isinstance(question, str) or not question.strip():
            return Reply("Please type a question.", "invalid")
        if len(question) > MAX_CHARS:
            return Reply(f"Please shorten the question to {MAX_CHARS} characters.", "invalid")
        q = clean_text(question)
        if not q:
            return Reply("Please type a question.", "invalid")
        if q in GREETING or q in ("help", "what can you do"):
            return Reply(
                "Hello! I can help with PNEC admissions, programmes, fees and student services. Try a question below.",
                "greeting",
                suggestions=tuple(r.question for r in self.records[:3]),
            )
        if q in THANKS:
            return Reply("You're welcome! Good luck with your studies.", "greeting")
        if q in self.index.exact:
            parts = [question]
        else:
            parts = [x.strip(" ?.") for x in MULTI.split(question) if clean_text(x)]
        if len(parts) > 3:
            return Reply("Please ask up to three questions at a time.", "invalid")
        previous = list(history or [])[-20:]
        responses = []
        for part in parts:
            reply = self._single(part, previous, local_model)
            previous.extend([{"role": "user", "content": part}, reply.history_entry()])
            responses.append(reply)
        if len(responses) == 1:
            return responses[0]
        sources = tuple(dict.fromkeys(row for reply in responses for row in reply.sources))
        statuses = set(r.status for r in responses)
        return Reply(
            "\n\n".join(dict.fromkeys(r.text for r in responses)),
            "answered" if statuses == {"answered"} else ("partial" if sources else "unknown"),
            responses[-1].topic,
            sources,
            responses[-1].suggestions,
            tuple(z for r in responses for z in r.rankings),
            any(r.generated for r in responses),
            next((r.notice for r in responses if r.notice), ""),
        )


@lru_cache(maxsize=2)
def _build(path, version, neural):
    return Assistant(path, neural)


def get_assistant(path=None, neural=None):
    selected = Path(path or os.getenv("PNEC_DATA") or DEFAULT_DATA).expanduser().resolve()
    use_models = (os.getenv("PNEC_LEXICAL_ONLY") != "1") if neural is None else neural
    return _build(selected, selected.stat().st_mtime_ns, use_models)


def find_answer(user_question, chat_history=None):
    return get_assistant().ask(user_question, chat_history).text


def get_category(question):
    return [get_assistant().index.rank(question).category]
