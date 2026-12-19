"""Load the original three-column CSV format or the extended, cited format."""

import csv
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = ROOT / "data" / "pnec_dataset.csv"


@dataclass(frozen=True, slots=True)
class Record:
    id: str
    question: str
    answer: str
    category: str
    source: str = ""
    topic: str = ""
    aliases: tuple[str, ...] = ()
    reviewed: str = ""
    source_2: str = ""
    source_note: str = ""
    caution: str = ""

    @property
    def links(self):
        return tuple(dict.fromkeys(url for url in (self.source, self.source_2) if url))

    @property
    def variants(self):
        return (self.question, *self.aliases)


def valid_source(raw: str) -> str:
    try:
        url = urlsplit(raw)
        if (
            url.scheme in ("http", "https")
            and url.hostname
            and not url.username
            and not any(c in raw for c in ' <>\r\n\t"')
        ):
            return raw
    except ValueError:
        pass
    return ""


def read_records(path=DEFAULT_DATA) -> tuple[Record, ...]:
    records, ids, questions = [], set(), {}
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        headers = [s.strip().casefold() for s in (reader.fieldnames or [])]
        missing = {"question", "answer", "category"} - set(headers)
        if missing:
            raise ValueError("Missing CSV columns: " + ", ".join(sorted(missing)))
        if len(headers) != len(set(headers)):
            raise ValueError("Repeated CSV column name")
        reader.fieldnames = headers
        for row in reader:
            if None in row:
                raise ValueError(f"Check CSV quoting on line {reader.line_num}")
            data = {k: (v or "").strip() for k, v in row.items()}
            q, a, category = (data[k] for k in ("question", "answer", "category"))
            if not (q or a or category):
                continue
            if not (q and a and category):
                raise ValueError(f"Incomplete CSV row on line {reader.line_num}")
            key = data.get("id") or f"row-{reader.line_num}"
            normalized = " ".join(q.casefold().split())
            if normalized in questions:
                if questions[normalized] != a:
                    raise ValueError(f'Conflicting answers to "{q}" on line {reader.line_num}')
                continue
            if key in ids:
                raise ValueError(f"Duplicate id {key} on line {reader.line_num}")
            questions[normalized] = a
            ids.add(key)
            source = next(
                (
                    data[name]
                    for name in (
                        "source",
                        "source_link",
                        "source_url",
                        "link",
                        "url",
                        "source link",
                    )
                    if data.get(name)
                ),
                "",
            )
            # Imported files sometimes put two URLs in a single source_url field.
            links = list(
                dict.fromkeys(
                    url
                    for value in (source, data.get("source_2", ""))
                    for part in value.split("|")
                    if (url := valid_source(part.strip()))
                )
            )
            aliases = tuple(
                dict.fromkeys(v.strip() for v in data.get("aliases", "").split("|") if v.strip())
            )
            records.append(
                Record(
                    key,
                    q,
                    a,
                    category,
                    links[0] if links else "",
                    data.get("topic", "").lower(),
                    aliases,
                    data.get("reviewed", ""),
                    links[1] if len(links) > 1 else "",
                    data.get("source_note", ""),
                    data.get("caution", ""),
                )
            )
    if not records:
        raise ValueError("Add at least one question, answer and category to the CSV.")
    return tuple(records)
