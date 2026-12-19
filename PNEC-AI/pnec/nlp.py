"""Surface forms, longest phrase matching, domain-aware spelling and stemming."""

import re
import threading
import unicodedata
from collections import defaultdict
from functools import lru_cache

from rapidfuzz.distance import DamerauLevenshtein
from snowballstemmer import stemmer

WORDS = re.compile(r"[^\W_]+", re.UNICODE)


def clean_text(text):
    text = unicodedata.normalize("NFKC", str(text)).casefold()
    text = re.sub(r"['’]s\b", "", text)
    return " ".join(WORDS.findall(text))


# Preserve numbers, negation and distinctions such as fee vs fine, BS vs MS.
STOP = frozenset(
    """
a an the has have had many much long exactly right now today do does did can could would should may shall will you please for of
to at on by or is are was were am my your our me i we us here people who anywhere buy he she his her it
its there their they them this that these those from with and in be been being
if any about how which what when tell give get know want need find more like just
also some something pnec nust college university campus student students hello
ka ki kay ke ko hai hain han hy ha he kya kia kon meri mera mujhe mujhy muje
main mein mai men par pe se ek aur bhi tu toh ko mujhay krna karna hota hoti
kitni kitne kitna kitnay hotay kar sakta sakti mil milta milti milay hai haan please kindly
""".split()
)
PHRASES = {
    "location": "location|address|directions|where|located|venue|venues|which cities|which city|kahan|kidhar|kaha|kidr|kahn|کہاں",
    "hours": "what time|hours|how late|timing|timings|opening hours|working hours|opening time|closing time|when open|opens|open|closing|closes|close|closed|time|kab|kitne baje|kitnay bajay|waqt|khulti|band hoti|اوقات|کب",
    "book limit": "number of books|how many books|maximum books|book limit",
    "credit": "credit hour|credit hours|credit",
    "lost": "lose|lost|losing|misplace|misplaced",
    "phone": "telephone|tel|mobile number|phone number|number|call|helpline|fone|phone|نمبر",
    "email": "e mail|email address|email id|email|mail|ای میل",
    "contact": "reach out|get in touch|contact details|rabta|raabta|contact|رابطہ",
    "information desk": "admin office|administration|reception|general enquiries|information desk",
    "entry test": "net|nust entry test|entry test|entrance exam|admission test",
    "power systems": "psrl|power systems research lab|power systems lab|power systems",
    "non destructive testing": "ndt|non destructive testing|nondestructive testing",
    "wifi": "wifi|wi fi",
    "weekend hours": "weekend|weekends|saturday|sunday",
    "department count": "number of departments|how many departments",
    "mess": "mess|hostel mess",
    "computer science": "cs|bs cs|bscs|bs computer science|computer sciences|computer science|کمپیوٹر سائنس",
    "cyber security": "cybersecurity|cyber security",
    "data science": "msds|data science",
    "artificial intelligence": "ai|artificial intelligence",
    "electrical engineering": "ee|bee|electrical engineering",
    "mechanical engineering": "mechanical engineering|mechanical engg",
    "head department": "hod|heads|head of department|head of the department",
    "vacancy": "vacant|vacancies|vacancy",
    "membership": "member|membership",
    "found": "established|founded|set up|started operating",
    "route": "routes|route|stops|areas covered|areas are covered",
    "duration": "how long|duration|years long",
    "undergraduate": "ug|bachelors|bachelor|undergrad|undergraduate|under graduate",
    "postgraduate": "pg|postgraduate|post graduate|masters|master",
    "phd": "doctorate|doctoral|ph d|phd",
    "qalam": "qalam|cms",
    "hostel": "dorm|dorms|hostels|accommodation|dormitory|housing|hostel|ہاسٹل",
    "library": "librarian|libraries|lib|library|لائبریری|کتب خانہ",
    "borrow": "borrow|loan|issue|issue books|check out|borrowing|loan period|keep a book",
    "renew": "renewal|reissue|re issue|extend a loan|renew",
    "late fine": "overdue|past the due date|after the due date|late return|penalty|late fee|fine|jurmana|jurmaana",
    "transport": "bus|buses|shuttle|commute|commuting|pick and drop|pick up|pickup|transportation|transport|بس|ٹرانسپورٹ",
    "cafeteria": "cafe|cafeteria|canteen|food|snacks|refreshments|refreshment|grab a bite|lunch|hungry|dining|eat|khana|khaana|کینٹین|کھانا",
    "tuition": "tuition|semester fee|semester fees|tution",
    "fee": "how much is|how much are|fees|fee|charges|cost|costs|charge|price|fare|rent|kharcha|kitni fees|فیس",
    "financial aid": "financial aid|financial assistance|scholarships|scholarship|funding|wazifa|وظیفہ|سکالرشپ",
    "admission": "admission|admissions|dakhla|daakhla|داخلہ",
    "apply": "apply|sign up|procedure|tareeqa|tareeka|application process|kaise apply|kese apply|kaise milega|درخواست",
    "eligibility": "how many marks|eligible|eligibility|requirements|minimum marks|اہلیت",
    "deadline": "applications close|registration close|admissions close|deadline|last date|closing date|aakhri tareekh|آخری تاریخ",
    "program": "course list|degree|degrees|program|programmes|programs|programme",
    "sports": "sports|sport|games|khel",
    "gym": "fitness center|gymnasium|workout|work out|gym",
    "clubs": "societies|society|clubs|club|student life|extracurricular",
    "sick bay": "sick bay|medical facility|clinic|doctor|dispensary",
    "student card": "college id|identity card|id card|student card",
    "registrar": "registrar|رجسٹرار",
    "student adviser": "civilian student adviser|civilian student advisor|csa|student affairs",
    "attendance": "attendance|haazri|حاضری",
}
TOPICS = (
    "entry test",
    "power systems",
    "non destructive testing",
    "embedded systems",
    "video analytics",
    "robotics",
    "mess",
    "computer science",
    "cyber security",
    "data science",
    "artificial intelligence",
    "electrical engineering",
    "mechanical engineering",
    "naval architecture",
    "maritime sciences",
    "student adviser",
    "student card",
    "sick bay",
    "financial aid",
    "registrar",
    "hostel",
    "library",
    "transport",
    "cafeteria",
    "sports",
    "clubs",
    "attendance",
    "stationery",
    "uniform",
    "tuition",
    "qalam",
    "lms",
    "admission",
    "postgraduate",
    "phd",
    "downloads",
    "faculty",
    "timetable",
    "complaints",
    "exams",
    "career",
    "parking",
    "events",
    "website",
    "wifi",
)
TOPIC_MAP = {
    "book": "library",
    "books": "library",
    "textbook": "library",
    "thesis": "library",
    "gym": "sports",
    "warden": "hostel",
    "information desk": "college",
    "reception": "college",
    "nfaaf": "financial aid",
    "dining": "cafeteria",
    "lunch": "cafeteria",
    "leave": "attendance",
    "department": "departments",
}
FACETS = {
    "contact",
    "phone",
    "email",
    "location",
    "hours",
    "fee",
    "apply",
    "eligibility",
    "deadline",
    "route",
    "routes",
    "vacancy",
    "vacancies",
    "available",
    "open",
    "head",
    "number",
}
THREAD = threading.local()


@lru_cache(maxsize=4096)
def stem(word):
    if len(word) < 4 or not word.isascii() or not word.isalpha():
        return word
    if not hasattr(THREAD, "stemmer"):
        THREAD.stemmer = stemmer("english")
    return THREAD.stemmer.stemWord(word)


class PhraseTrie:
    """Use the longest complete phrase at each position, e.g. 'email address'."""

    def __init__(self, mapping):
        self.root = {}
        for canonical, choices in mapping.items():
            for variant in choices.split("|"):
                node = self.root
                for part in clean_text(variant).split():
                    node = node.setdefault(part, {})
                node[None] = canonical.split()

    def replace(self, tokens):
        i = 0
        while i < len(tokens):
            j, node, end, chosen = i, self.root, i + 1, [tokens[i]]
            while j < len(tokens) and tokens[j] in node:
                node = node[tokens[j]]
                j += 1
                if None in node:
                    chosen, end = node[None], j
            yield from chosen
            i = end


TRIE = PhraseTrie(PHRASES)


def canonical(text):
    return list(TRIE.replace(clean_text(text).split()))


def terms(words):
    return [stem(token) for token in words if token not in STOP]


def contains(words, phrase):
    return " " + phrase + " " in " " + " ".join(words) + " "


def topic_for(words):
    for topic in TOPICS:
        if contains(words, topic):
            return topic
    for word, topic in TOPIC_MAP.items():
        if contains(words, word):
            return topic
    return ""


class Spelling:
    """Limit Damerau-Levenshtein work using length buckets and a 1-edit cap."""

    def __init__(self, texts, answers=()):
        self.known = set(STOP)
        for text in [*texts, *PHRASES.values()]:
            self.known.update(clean_text(text).split())
        self.buckets = defaultdict(list)
        for word in sorted(self.known - STOP):
            if word.isalpha() and word.isascii() and len(word) >= 5:
                self.buckets[len(word)].append(word)

        # Preserve inflections and answer vocabulary without turning arbitrary
        # answer tokens (e.g. a person's name) into suggested corrections.
        for answer in answers:
            self.known.update(clean_text(answer).split())
        self.known_stems = {stem(word) for word in self.known}

    def correct(self, text):
        out, changes = [], []
        for word in clean_text(text).split():
            replacement = word
            if (
                word not in self.known
                and stem(word) not in self.known_stems
                and 5 <= len(word) <= 24
                and word.isascii()
                and word.isalpha()
            ):
                candidates = [
                    v
                    for n in range(len(word) - 1, len(word) + 2)
                    for v in self.buckets[n]
                    if word[0] == v[0] and DamerauLevenshtein.distance(word, v, score_cutoff=1) <= 1
                ]
                if len(candidates) == 1:
                    replacement = candidates[0]
                    changes.append((word, replacement))
            out.append(replacement)
        return " ".join(out), tuple(changes)


def resolve_follow_up(question, history):
    """Use user turns or the previous accepted topic, never assistant facts."""
    words = canonical(question)
    if not history:
        return question
    explicit = topic_for(words)
    raw = clean_text(question).split()
    if explicit or (set(raw) & {"pnec", "nust"} and not set(raw) & {"its", "their", "it", "they"}):
        return question
    short = len(raw) <= 7 and bool(
        set(words) & FACETS
        or set(raw) & {"cost", "weekends", "weekend", "directions", "there", "them", "vacancies"}
    )
    pronoun = bool(
        set(raw)
        & {"it", "its", "their", "them", "they", "uska", "uski", "wahan", "iski", "iska", "unke"}
    )
    if not (short or pronoun or " ".join(raw).startswith(("what about", "how about", "and "))):
        return question
    for msg in reversed(list(history)[-20:]):
        if msg.get("role") == "assistant" and "topic" in msg:
            if msg.get("status") == "unknown" or (
                msg.get("status") == "clarify" and not msg.get("topic")
            ):
                return question
            topic = msg["topic"]
            if topic:
                return ("PNEC" if topic == "college" else topic) + " " + question
        if msg.get("role") == "user":
            prev = canonical(msg.get("content", ""))
            topic = topic_for(prev)
            if topic:
                return ("PNEC" if topic == "college" else topic) + " " + question
            if len(set(terms(prev)) - FACETS) > 1:
                break
    return question
