"""Build and inspect the index and supervised category model from a trusted CSV."""

import argparse
from collections import Counter

from chatbot import get_assistant


def predict_category(user_question):
    return get_assistant().index.rank(user_question).category


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", help="Path to your questions CSV")
    parser.add_argument("--lexical", action="store_true")
    args = parser.parse_args()
    assistant = get_assistant(args.data, neural=not args.lexical)
    model = assistant.index
    print(
        f"{model.mode} search • {len(assistant.records)} answers • {len(model.owner)} question variants"
    )
    print(
        f"{len(model.lex.postings)} distinct terms in BM25 • {model.words.shape[1]} word features • {model.chars.shape[1]} character features"
    )
    if model.classifier is not None:
        print("Trained class-balanced logistic regression in memory.")
    else:
        print("One category. Using that label directly.")
    if model.models:
        print(f"Indexed {model.vectors.shape[1]}-dimensional MiniLM vectors. Local reranker ready.")
    for label, count in Counter(r.category for r in assistant.records).most_common():
        print(f"  {label}  {count}")
    print(f"Answers without a usable link  {sum(not r.source for r in assistant.records)}")
    print("The app rebuilds from the CSV automatically. No separate training step is necessary.")


if __name__ == "__main__":
    main()
