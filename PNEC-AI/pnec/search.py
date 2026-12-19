"""Two-stage hybrid search. Only the short list goes to the cross-encoder."""

import heapq
import math
import warnings
from collections import Counter, defaultdict
from dataclasses import dataclass

import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from .knowledge import Record
from .nlp import Spelling, canonical, clean_text, terms, topic_for


class BM25:
    """One posting per term/document pair. Precompute document weights once."""

    def __init__(self, documents, k1=1.4, b=0.75):
        self.size = len(documents)
        avg = max(1, sum(map(len, documents)) / self.size)
        counts = [Counter(doc) for doc in documents]
        df = Counter(term for count in counts for term in count)
        self.idf = {t: math.log1p((self.size - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.postings = defaultdict(list)
        for i, count in enumerate(counts):
            norm = k1 * (1 - b + b * len(documents[i]) / avg)
            for term, freq in count.items():
                weight = self.idf[term] * (k1 + 1) * freq / (freq + norm)
                self.postings[term].append((i, weight))

    def scores(self, query):
        raw = np.zeros(self.size, dtype=np.float32)
        scale = 0.0
        for token in dict.fromkeys(query):
            scale += self.idf.get(token, 2.0)
            for i, weight in self.postings.get(token, ()):
                raw[i] += weight
        return np.minimum(raw / max(scale, 1.0), 1.0)


@dataclass(frozen=True, slots=True)
class Hit:
    record: Record
    score: float
    lexical: float
    semantic: float
    cross: float
    coverage: float
    overlap: int
    topic_match: bool
    exact: bool


@dataclass(frozen=True, slots=True)
class Ranking:
    hits: tuple[Hit, ...]
    tokens: tuple[str, ...]
    category: str
    topic: str
    changes: tuple
    mode: str
    query: str


class SearchIndex:
    def __init__(self, records, neural=True):
        self.records = records
        self.models = None
        self.warning = ""
        variants = [(i, q) for i, row in enumerate(records) for q in row.variants]
        self.owner = np.asarray([i for i, _ in variants])
        texts = [q for _, q in variants]
        self.spelling = Spelling(texts, (r.answer for r in records))
        self.exact = {}
        self.topics = defaultdict(list)
        self.row_terms = []
        self.row_words = []
        for i, record in enumerate(records):
            all_words = set()
            for q in record.variants:
                self.exact.setdefault(clean_text(q), i)
                all_words.update(canonical(q))
            self.topics[record.topic or topic_for(canonical(record.question))].append(i)
            self.row_terms.append(set(terms(all_words)))
            self.row_words.append(all_words)
        self.topics = dict(self.topics)
        docs = [terms(canonical(q)) for q in texts]
        self.lex = BM25(docs)
        # Index answer wording separately. Let it break ties without letting
        # incidental contacts or footnotes dominate the student's actual intent.
        self.answer_lex = BM25([terms(canonical(row.answer)) for row in records])
        self.char = TfidfVectorizer(
            analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, dtype=np.float32
        )
        self.word = TfidfVectorizer(
            tokenizer=str.split,
            token_pattern=None,
            lowercase=False,
            ngram_range=(1, 2),
            sublinear_tf=True,
            dtype=np.float32,
        )
        self.chars = self.char.fit_transform([clean_text(q) or "empty" for q in texts])
        self.words = self.word.fit_transform([" ".join(doc) or "__empty__" for doc in docs])
        labels = [records[i].category for i, _ in variants]
        self.classifier = None
        if len(set(labels)) > 1:
            self.classifier = LogisticRegression(
                C=5.0, max_iter=400, class_weight="balanced", random_state=42
            )
            self.classifier.fit(hstack([self.words, self.chars]), labels)
        if neural:
            try:
                from .neural import load_models

                models = load_models()
                self.vectors = models.embed(texts)
                self.models = models
            except Exception as exc:
                self.warning = (
                    f"Local transformers unavailable ({type(exc).__name__}). Using lexical search."
                )
                warnings.warn(self.warning, RuntimeWarning, stacklevel=2)

    @property
    def mode(self):
        return "Hybrid" if self.models else "Lexical"

    def rank(self, question, k=5):
        corrected, changes = self.spelling.correct(question)
        words = canonical(corrected)
        topic = topic_for(words)
        tokens = tuple(dict.fromkeys(terms(words)))
        n = len(self.records)
        wc = self.word.transform([" ".join(terms(words))])
        cc = self.char.transform([corrected])
        if self.classifier is not None:
            probabilities = self.classifier.predict_proba(hstack([wc, cc]))[0]
            category = str(self.classifier.classes_[probabilities.argmax()])
            cat = dict(zip(self.classifier.classes_, probabilities))
        else:
            category = self.records[0].category
            cat = {category: 1.0}
        prior = np.asarray([cat[r.category] for r in self.records])
        bow = (self.words @ wc.T).toarray().ravel()
        char = (self.chars @ cc.T).toarray().ravel()
        bm = self.lex.scores(tokens)
        lexical = np.zeros(n)
        np.maximum.at(lexical, self.owner, 0.42 * bm + 0.34 * bow + 0.24 * char)
        dense = np.zeros(n)
        if self.models:
            cosine = self.vectors @ self.models.embed([corrected])[0]
            np.maximum.at(dense, self.owner, cosine)
        overlap = np.array([len(s.intersection(tokens)) for s in self.row_terms])
        coverage = overlap / max(len(tokens), 1)
        is_topic = np.zeros(n, dtype=bool)
        if topic:
            is_topic[self.topics.get(topic, [])] = True
        exact = self.exact.get(corrected)
        # Prefer records that address the requested detail, particularly for
        # questions spanning two topics (e.g. computing + tuition).
        facets = set(words) & {
            "fee",
            "tuition",
            "phone",
            "email",
            "hours",
            "deadline",
            "eligibility",
            "apply",
            "vacancy",
            "route",
            "head",
            "lost",
            "limit",
            "location",
        }
        facet_bonus = np.asarray(
            [len(facets & row) / max(len(facets), 1) for row in self.row_words]
        )
        if set(tokens) <= {"phone", "contact", "email", "locat"} and set(corrected.split()) & {
            "pnec",
            "campus",
            "nust",
            "college",
        }:
            is_topic[self.topics.get("college", [])] = True
        # Class probabilities can adjust ties, never discard another category.
        preliminary = (
            0.46 * lexical + 0.22 * coverage + 0.06 * prior + 0.09 * is_topic + 0.115 * facet_bonus
        )
        preliminary += 0.065 * self.answer_lex.scores(tokens)
        # A missing item and an item on loan can have identical department
        # words. Prefer the record that actually describes the requested event.
        for action in {"lost", "renew", "deadline", "vacancy"}.intersection(words):
            preliminary -= 0.16 * np.asarray([action not in row for row in self.row_words])
        if self.models:
            preliminary += 0.30 * dense
        else:
            preliminary += 0.19 * lexical + 0.10 * coverage
        if exact is not None:
            preliminary[exact] = 2
        shortlist = heapq.nlargest(max(k, 8), range(n), key=preliminary.__getitem__)
        cross = np.zeros(n)
        if self.models:
            cross[shortlist] = self.models.rerank(corrected, [self.records[i] for i in shortlist])
        hits = []
        for i in shortlist:
            score = preliminary[i]
            if self.models:
                score = 0.79 * score + 0.21 * cross[i]
            if exact == i:
                score = 1.0
            hits.append(
                Hit(
                    self.records[i],
                    float(1 if exact == i else min(score, 0.999)),
                    float(lexical[i]),
                    float(dense[i]),
                    float(cross[i]),
                    float(coverage[i]),
                    int(overlap[i]),
                    bool(is_topic[i]),
                    exact == i,
                )
            )
        return Ranking(
            tuple(heapq.nlargest(k, hits, key=lambda h: h.score)),
            tokens,
            category,
            topic,
            changes,
            self.mode,
            corrected,
        )
