"""Terminal UI. Run interactively, ask one question, or read a form image."""

import argparse
import json
from collections import deque
from pathlib import Path

from chatbot import get_assistant


def main():
    cli = argparse.ArgumentParser(description="PNEC AI • campus information and local form reader")
    cli.add_argument("question", nargs="*")
    cli.add_argument("--data", type=Path, help="Path to a compatible CSV")
    cli.add_argument("--lexical", action="store_true", help="Use the low-memory index only")
    cli.add_argument(
        "--explain", action="store_true", help="Display classification and ranking details"
    )
    cli.add_argument(
        "--json", action="store_true", help="Return machine-readable results for one question"
    )
    cli.add_argument("--model", help="Optional local Ollama tag such as qwen3:1.7b")
    cli.add_argument("--image", type=Path, help="Read a JPEG, WebP or PNG locally")
    args = cli.parse_args()
    if args.image:
        from pnec.documents import MAX_BYTES, analyze_document

        try:
            with args.image.open("rb") as f:
                analysis = analyze_document(f.read(MAX_BYTES + 1))
            print(analysis.summary())
        except (OSError, RuntimeError, ValueError) as exc:
            cli.error(str(exc))
        return
    if args.json and not args.question:
        cli.error("Provide a question with --json.")
    try:
        bot = get_assistant(args.data, False if args.lexical else None)
    except (OSError, ValueError) as exc:
        cli.error(str(exc))
    memory = deque(maxlen=20)
    if not args.question:
        print(f"PNEC AI  /  {bot.index.mode} search  /  {len(bot.records)} answers")
        print("Enter a question. Use /clear to forget this chat or /exit to leave.")
    while True:
        try:
            q = " ".join(args.question) if args.question else input("\nYou  › ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() in {"/exit", "exit", "quit", "bye"}:
            break
        if q.lower() == "/clear":
            memory.clear()
            if args.question:
                break
            continue
        answer = bot.ask(q, memory, args.model)
        if args.json:
            print(
                json.dumps(
                    {
                        "answer": answer.text,
                        "status": answer.status,
                        "mode": bot.index.mode,
                        "generated": answer.generated,
                        "notice": answer.notice,
                        "sources": [
                            {
                                "id": r.id,
                                "url": r.source,
                                "urls": r.links,
                                "question": r.question,
                                "source_note": r.source_note,
                                "caution": r.caution,
                            }
                            for r in answer.sources
                        ],
                        "suggestions": answer.suggestions,
                    },
                    ensure_ascii=False,
                )
            )
            return
        print("\nPNEC AI  ›", answer.text)
        if answer.notice:
            print(answer.notice)
        for source in dict.fromkeys(url for r in answer.sources for url in r.links):
            print("Source  ·", source)
        for row in answer.sources:
            if row.source_note:
                print(f"Record {row.id}  · {row.source_note}")
        if answer.suggestions and not answer.sources:
            for suggestion in answer.suggestions:
                print("  •", suggestion)
        if args.explain:
            for r in answer.rankings:
                print(
                    f"Query  {r.query}  |  Category  {r.category}  |  Stems  {', '.join(r.tokens)}"
                )
                for h in r.hits[:3]:
                    print(
                        f"{h.score:.3f}  {h.record.question}  (lexical {h.lexical:.2f}, semantic {h.semantic:.2f}, reranker {h.cross:.2f})"
                    )
        if args.question:
            break
        memory.extend([{"role": "user", "content": q}, answer.history_entry()])


if __name__ == "__main__":
    main()
