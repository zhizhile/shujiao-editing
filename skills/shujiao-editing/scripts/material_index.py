"""Record and look up reusable material leads across editing jobs."""

import argparse
import json
import os
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def save_record(directory, entry):
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=directory, delete=False, suffix=".partial"
    ) as output:
        temp_path = Path(output.name)
        try:
            json.dump(entry, output, ensure_ascii=False, indent=2)
            output.write("\n")
        except BaseException:
            output.close()
            temp_path.unlink(missing_ok=True)
            raise
    try:
        temp_path.rename(temp_path.with_suffix(".json"))
    finally:
        temp_path.unlink(missing_ok=True)


def lookup(directory, queries):
    entries = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in directory.glob("*.json")
    ]
    entries.sort(key=lambda entry: entry["recorded_at"], reverse=True)
    results = []
    for query in queries:
        term = normalize(query)
        exact, related, misses = [], [], []
        for entry in entries:
            names = [normalize(name) for name in [entry["subject"], *entry["aliases"]]]
            if entry["result"] == "miss":
                if term in names:
                    misses.append(entry)
            elif term in names:
                exact.append(entry)
            elif any(term in name for name in names):
                related.append(entry)
        found = []
        seen = set()
        for entry in exact + related:
            identity = (os.path.normcase(entry["path"]), entry["segment"])
            if identity not in seen:
                found.append(entry)
                seen.add(identity)
        results.append({"query": query, "found": found[:5], "misses": misses[:5]})
    return results


def main():
    codex_dir = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--index-dir", type=Path, default=codex_dir / "shujiao-editing-data" / "materials"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    search = commands.add_parser("lookup")
    search.add_argument("queries", nargs="+")
    record = commands.add_parser("record")
    record.add_argument("result", choices=("found", "miss"))
    record.add_argument("subject")
    record.add_argument("--alias", action="append", default=[])
    record.add_argument("--path", type=Path)
    record.add_argument("--segment")
    record.add_argument("--scope", action="append", default=[])
    record.add_argument("--keyword", action="append", default=[])
    record.add_argument("--note", required=True)
    args = parser.parse_args()

    if args.command == "lookup":
        if any(not normalize(query) for query in args.queries):
            parser.error("Search terms must be nonempty.")
        print(json.dumps(lookup(args.index_dir, args.queries), ensure_ascii=False, indent=2))
        return

    if not normalize(args.subject) or not normalize(args.note) or any(
        not normalize(value) for value in (*args.alias, *args.scope, *args.keyword)
    ):
        parser.error("Subject, note, and supplied search details must be nonempty.")
    if args.result == "found" and (args.path is None or not args.path.is_absolute()):
        parser.error("A found material needs an absolute path.")
    if args.result == "miss" and (not args.scope or not args.keyword or args.path or args.segment):
        parser.error("A miss needs searched scope and keywords, with no asset path or segment.")

    save_record(args.index_dir, {
        "subject": args.subject,
        "aliases": args.alias,
        "result": args.result,
        "path": str(args.path) if args.path else None,
        "segment": args.segment,
        "scope": args.scope,
        "keywords": args.keyword,
        "note": args.note,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    })


if __name__ == "__main__":
    main()
