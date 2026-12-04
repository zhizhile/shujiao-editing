"""Reuse exact fonts, sound effects and native voice effects across edits."""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree

from material_index import normalize, save_record


KINDS = ("font", "sound", "voice-effect")
BUNDLED_FONTS = {
    "SourceHanSansCN-Regular.otf": (
        "思源黑体 CN Regular", "思源黑体 Regular", "思源黑体", "Source Han Sans CN Regular",
    ),
    "SmileySans-Oblique.ttf": ("得意黑", "Smiley Sans", "Smiley Sans Oblique"),
}


def fingerprint(path):
    try:
        info = Path(path).stat()
    except OSError:
        return None
    return [info.st_size, info.st_mtime_ns] if Path(path).is_file() else None


def jianying_fonts():
    root = Path(os.environ["LOCALAPPDATA"]) / "JianyingPro"
    apps = root / "Apps"
    folders = [root / "User Data/Resources/Font"]
    try:
        packet = ElementTree.parse(apps / "JianyingProPacket.xml")
        build = packet.find(".//full_appver")
        value = build.get("value", "") if build is not None else ""
        if re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", value):
            folders.append(apps / value / "Resources/Font")
    except (OSError, ElementTree.ParseError):
        pass
    for folder in folders:
        if not folder.is_dir():
            continue
        for path in sorted(folder.iterdir()):
            if path.suffix.casefold() in {".ttf", ".otf", ".ttc"} and path.is_file():
                yield {"names": (path.name, path.stem), "file": str(path), "source": "jianying"}


def local_fonts():
    fonts = Path(__file__).resolve().parents[1] / "assets/starter/fonts"
    for filename, names in BUNDLED_FONTS.items():
        path = fonts / filename
        if path.is_file():
            yield {"names": (*names, filename, path.stem), "file": str(path), "source": "bundle"}
    if sys.platform != "win32":
        return

    yield from jianying_fonts()

    import winreg

    roots = (
        (winreg.HKEY_CURRENT_USER, Path(os.environ["LOCALAPPDATA"]) / "Microsoft/Windows/Fonts"),
        (winreg.HKEY_LOCAL_MACHINE, Path(os.environ["WINDIR"]) / "Fonts"),
    )
    for hive, directory in roots:
        try:
            key = winreg.OpenKey(hive, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts")
        except OSError:
            continue
        with key:
            for i in range(winreg.QueryInfoKey(key)[1]):
                label, value, _ = winreg.EnumValue(key, i)
                if not isinstance(value, str) or not value:
                    continue
                path = directory / os.path.expandvars(value)
                label = re.sub(r" \((TrueType|OpenType)\)$", "", label, flags=re.IGNORECASE)
                if path.is_file():
                    yield {"names": (label, path.name, path.stem), "file": str(path), "source": "windows"}


def lookup(directory, kind, queries, profile, build):
    entries = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in directory.glob("*.json")
    ]
    entries.sort(key=lambda item: item["recorded_at"], reverse=True)
    results = []
    for query in queries:
        term = normalize(query)
        matching = [
            item for item in entries
            if item["kind"] == kind
            and term in map(normalize, [item["name"], *item["aliases"]])
            and (item["profile"] is None or item["profile"] == profile)
        ]
        misses = [
            item for item in matching
            if item["result"] == "unavailable" and item["build"] == build
        ]
        latest_app_miss = next((item for item in misses if item["profile"] == profile), None)
        verified, stale, seen = [], [], set()
        for item in matching:
            if item["result"] != "verified":
                continue
            key = (item["file"], item["locator"], item["profile"])
            if key in seen:
                continue
            seen.add(key)
            if item["file"]:
                current = fingerprint(item["file"]) == item["fingerprint"]
            else:
                current = item["build"] == build and (
                    latest_app_miss is None or item["recorded_at"] > latest_app_miss["recorded_at"]
                )
            (verified if current else stale).append(item)
        results.append({"query": query, "verified": verified[:5], "stale": stale[:3],
                        "prior_unavailable": misses[:1], "local_candidates": []})
    unresolved = [result for result in results if not result["verified"]]
    if kind == "font" and unresolved:
        fonts = list(local_fonts())
        for result in unresolved:
            term = normalize(result["query"])
            result["local_candidates"] = [
                font for font in fonts if term in map(normalize, font["names"])
            ][:5]
    return results


def main():
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index-dir", type=Path, default=home / "shujiao-editing-data" / "style-resources")
    commands = parser.add_subparsers(dest="command", required=True)
    search = commands.add_parser("lookup")
    search.add_argument("kind", choices=KINDS)
    search.add_argument("queries", nargs="+")
    record = commands.add_parser("record")
    record.add_argument("kind", choices=KINDS)
    record.add_argument("result", choices=("verified", "unavailable"))
    record.add_argument("name")
    record.add_argument("--alias", action="append", default=[])
    record.add_argument("--file", type=Path)
    record.add_argument("--locator", help="Exact Jianying library or menu location and resource ID if visible")
    record.add_argument("--note", required=True)
    for command in (search, record):
        command.add_argument("--profile", help="Stable label for the current Jianying account")
        command.add_argument("--build", help="Current Jianying build for UI references")
    args = parser.parse_args()
    if args.command == "lookup":
        if not all(map(normalize, args.queries)):
            parser.error("Search terms must be nonempty.")
        print(json.dumps(lookup(args.index_dir, args.kind, args.queries, args.profile, args.build),
                         ensure_ascii=False, indent=2))
        return

    if not all(map(normalize, [args.name, args.note, *args.alias])):
        parser.error("Name, aliases and observation must be nonempty.")
    if args.result == "verified" and bool(args.file) == bool(args.locator):
        parser.error("A verified entry needs either an absolute --file or an app --locator.")
    if args.result == "unavailable" and (args.file or args.locator):
        parser.error("Record the unavailable location or reason in --note.")
    if args.locator and not (args.profile and args.build):
        parser.error("App locators need both --profile and --build.")
    file_stamp = fingerprint(args.file) if args.file and args.file.is_absolute() else None
    if args.file and file_stamp is None:
        parser.error("The resource needs an existing absolute file path.")
    save_record(args.index_dir, {
        "kind": args.kind, "result": args.result, "name": args.name, "aliases": args.alias,
        "file": str(args.file) if args.file else None, "fingerprint": file_stamp,
        "locator": args.locator, "profile": args.profile, "build": args.build,
        "note": args.note, "recorded_at": datetime.now(timezone.utc).isoformat(),
    })


if __name__ == "__main__":
    main()
