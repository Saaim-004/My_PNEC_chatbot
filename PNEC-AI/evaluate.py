"""Reproducible local retrieval comparison. Evaluation examples are never indexed."""

import argparse
import csv
import json
import time
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import f1_score

from chatbot import Assistant
from pnec.knowledge import DEFAULT_DATA, ROOT, read_records
from pnec.nlp import clean_text


def evaluate(dataset=DEFAULT_DATA, cases=ROOT / "data/evaluation.tsv", include_hybrid=True):
    records = read_records(dataset)
    ids = {r.id: r for r in records}
    with Path(cases).open(encoding="utf-8-sig", newline="") as f:
        samples = list(csv.DictReader(f, delimiter="\t"))
    if not samples or not set(samples[0]) >= {"question", "expected"}:
        raise ValueError("Provide a TSV with question and expected ID columns.")
    # Several rows can give equivalent answers to the same paraphrase.
    accepted = [set(row["expected"].split("|")) for row in samples]
    if any("-" in group and len(group) > 1 for group in accepted):
        raise ValueError("Do not mix abstention and accepted record IDs.")
    if bad := set().union(*accepted) - {"-"} - ids.keys():
        raise ValueError(f"Evaluation refers to missing answer IDs: {sorted(bad)}")
    known = {clean_text(v) for r in records for v in r.variants}
    exact = sum(clean_text(r["question"]) in known for r in samples)
    counts = Counter("uncovered" if s["expected"] == "-" else "covered" for s in samples)
    if not all(counts[k] for k in ["covered", "uncovered"]):
        raise ValueError("Include both answerable and unsupported questions in the evaluation.")
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
    matrix = vectorizer.fit_transform(r.question for r in records)
    report = {"cases": len(samples), **counts, "exact_alias_overlap": exact, "systems": {}}
    modes = ["question_tfidf", "lexical"] + (["hybrid"] if include_hybrid else [])
    for mode in modes:
        bot = None if mode == "question_tfidf" else Assistant(dataset, neural=mode == "hybrid")
        if mode == "hybrid" and not bot.index.models:
            raise RuntimeError(
                "Hybrid models unavailable. Use --lexical or install the full project."
            )
        correct = top1 = top3 = refused = 0
        times, misses, true_categories, predictions = [], [], [], []
        for row, options in zip(samples, accepted):
            query, expected = row["question"], row["expected"]
            t = time.perf_counter()
            if bot:
                reply = bot.ask(query)
                got = reply.sources[0].id if reply.sources else "-"
                top = [h.record.id for h in reply.rankings[0].hits[:3]] if reply.rankings else []
                if expected != "-":
                    true_categories.append(ids[expected.split("|")[0]].category)
                    predictions.append(reply.rankings[0].category if reply.rankings else "?")
            else:
                scores = (matrix @ vectorizer.transform([query]).T).toarray().ravel()
                order = np.argsort(-scores, kind="stable")[:3]
                top = [records[i].id for i in order]
                got = top[0] if scores[order[0]] >= 0.20 else "-"
            times.append((time.perf_counter() - t) * 1000)
            if expected == "-":
                refused += int(got == "-")
            else:
                correct += int(got in options)
                top1 += int(bool(options.intersection(top[:1])))
                top3 += int(bool(options.intersection(top)))
            if got not in options:
                misses.append({"query": query, "expected": expected, "returned": got})
        report["systems"][mode] = {
            "correct_answers": correct,
            "raw_top1": top1,
            "raw_top3": top3,
            "uncovered_abstained": refused,
            "correct_decisions": correct + refused,
            "category_macro_f1": round(
                float(f1_score(true_categories, predictions, average="macro", zero_division=0)), 3
            )
            if bot
            else None,
            "median_ms": round(float(np.median(times)), 1),
            "p95_ms": round(float(np.percentile(times, 95)), 1),
            "errors": misses,
        }
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--cases", type=Path, default=ROOT / "data/evaluation.tsv")
    parser.add_argument("--lexical", action="store_true", help="Skip neural inference")
    parser.add_argument("--output", type=Path, help="Write detailed JSON including all misses")
    args = parser.parse_args()
    report = evaluate(args.data, args.cases, not args.lexical)
    if args.output:
        args.output.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    print(
        f"Cases {report['cases']}  ·  Exact training question or alias overlap {report['exact_alias_overlap']}"
    )
    for name, scores in report["systems"].items():
        print(
            f"{name:18}  Answers {scores['correct_answers']}/{report['covered']}  "
            f"Top 3 {scores['raw_top3']}/{report['covered']}  "
            f"Abstained {scores['uncovered_abstained']}/{report['uncovered']}  "
            f"Median {scores['median_ms']} ms"
        )
