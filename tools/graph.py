"""Citation graph and search over the stored provisions (Python 3.11+).

python3 -m tools.graph related UStG 19
python3 -m tools.graph search "Gesamtumsatz Kleinunternehmer"
python3 -m tools.graph link-case STRE201310305 UStG 19
python3 -m tools.graph rebuild [--check]

`tools.law` writes graph/<act>/<version>/<section>.jsonl whenever it stores a
provision, one citation per line. Everything except graph/cases/ is derived
from law/ and can be rebuilt. Citations are found by pattern: a missing edge
does not show that there is no connection.
"""

import argparse
import json
from pathlib import Path
import re
import sqlite3
import sys

METHOD = "pattern-1"
NAMES = {
    "Abgabenordnung": "AO", "Einkommensteuergesetz": "EStG",
    "Umsatzsteuergesetz": "UStG", "Gewerbesteuergesetz": "GewStG",
    "Körperschaftsteuergesetz": "KStG", "Handelsgesetzbuch": "HGB",
    "Bürgerlichen Gesetzbuch": "BGB", "Bewertungsgesetz": "BewG",
    "Umwandlungssteuergesetz": "UmwStG", "Außensteuergesetz": "AStG",
    "Finanzgerichtsordnung": "FGO", "Zivilprozessordnung": "ZPO",
    "Umsatzsteuer-Durchführungsverordnung": "UStDV",
    "Einkommensteuer-Durchführungsverordnung": "EStDV",
}
BOOKS = dict(zip(
    "Ersten Zweiten Dritten Vierten Fünften Sechsten Siebten Achten Neunten "
    "Zehnten Elften Zwölften Dreizehnten Vierzehnten".split(),
    "I II III IV V VI VII VIII IX X XI XII XIII XIV".split()))
# In these ordinances "des Gesetzes" means the act they implement.
PARENT = {"UStDV": "UStG", "EStDV": "EStG", "GewStDV": "GewStG", "KStDV": "KStG"}

_WORD = (r"(?:Absatz|Absätzen?|Abs\.|Unterabsatz|Satz|Sätzen?|Halbsatz|Nummern?|"
         r"Nrn?\.|Buchstaben?|Buchst\.|Doppelbuchstaben?)")
_JOIN = r"(?:, | und | oder | bis | sowie )"
_NAME = r"[A-ZÄÖÜ][\wäöüß-]*"


def _values(n):
    # Letters count only as a, b or aa, bb; "in" or "im" is a word.
    return rf"(?:\d+[a-z]?|(?P<v{n}>[a-z])(?P=v{n})?)\b"


_DETAIL = (rf"(?:(?: {_WORD} {_values(1)}(?:{_JOIN}(?:{_WORD} )?{_values(2)})*)"
           rf"(?:, (?={_WORD}))?"
           r"|(?: (?:erste|zweite|dritte|vierte)[rsn]? "
           r"(?:Halbsatz|Alternative|Variante|Teilsatz))\b)*")
_SECTION = r"\d+[a-z]{0,2}\b"
_CITATION = re.compile(rf"§§? ?(?P<section>{_SECTION})(?P<detail>{_DETAIL})")
_NEXT = re.compile(rf"(?P<join>{_JOIN})(?P<section>{_SECTION})(?P<detail>{_DETAIL})")
_LAW = re.compile(
    r" (?:(?P<self>dieses Gesetzes|dieser Verordnung)"
    r"|(?P<parent>des Gesetzes)(?! (?:vom|über|zur|zum|gegen|betreffend)\b)"
    rf"|des (?P<book>{'|'.join(BOOKS)}) Buche?s Sozialgesetzbuch(?:e?s)?\b"
    rf"|(?:des|der) (?P<name>(?:{_NAME} )?{_NAME}(?:gesetz|gesetzbuch|ordnung)"
    r"|Bürgerlichen Gesetzbuch|Grundgesetz)(?:e?s)?\b"
    r"|(?:des|der) (?P<other>(?:Gesetzes|Verordnung|Richtlinie)\b[^,;.\n]{0,80})"
    r"|(?P<short>[A-ZÄÖÜ][a-zäöüß]*[A-ZÄÖÜ][\wÄÖÜäöüß]*)\b)")
_DIRECTIVE = re.compile(
    r"(?:Artikels?|Artikeln|Art\.) (?P<article>\d+[a-z]?)[^,;.\n]{0,60}? der "
    r"(?P<act>(?:Richtlinie|Verordnung) (?:\((?:EG|EU|EWG)\) (?:Nr\. )?)?"
    r"\d+/\d+(?:/(?:EG|EU|EWG))?)")


def _law_after(text, position, law):
    """Return (act or None, name if unresolved, basis, end)."""
    match = _LAW.match(text, position)
    if not match:
        return law, None, "implied", position
    if match["self"]:
        return law, None, "explicit", match.end()
    if match["parent"]:
        act = PARENT.get(law)
        return act, None if act else "Gesetz", "explicit", match.end()
    if match["book"]:
        return "SGB " + BOOKS[match["book"]], None, "explicit", match.end()
    if match["short"]:
        return match["short"], None, "explicit", match.end()
    name = match["name"] or match["other"].strip()
    return NAMES.get(name), None if name in NAMES else name, "explicit", match.end()


def citations(law, text):
    """Return the citations in a provision, in order."""
    found, position = [], 0
    while match := _CITATION.search(text, position):
        group = [(match, False)]
        end = match.end()
        if text.startswith("§§", match.start()):
            while more := _NEXT.match(text, end):
                if more["join"] == " bis ":
                    group[-1] = (group[-1][0], True)
                group.append((more, more["join"] == " bis "))
                end = more.end()
        act, name, basis, end = _law_after(text, end, law)
        for part, in_range in group:
            found.append({
                "act": act, "unresolved": name, "section": part["section"],
                "detail": part["detail"].strip(" ,") or None, "range": in_range,
                "basis": basis, "start": match.start(), "end": end})
        position = end
    # "die §§ 30, 80 und der Zweite Teil der Abgabenordnung"
    for item in found:
        if item["basis"] == "implied" and (
                tail := re.match(r"(?:, | und | oder | sowie )[^§.;\n]{1,150}?"
                                 r"(?= (?:des|der) )", text[item["end"]:])):
            for start in re.finditer(r" (?=(?:des|der) )", text[item["end"]:
                                     item["end"] + tail.end() + 80]):
                between = text[item["end"]:item["end"] + start.start()]
                if re.search(r"[§.;\n]", between):
                    break
                act, name, basis, _ = _law_after(text, item["end"] + start.start(), law)
                if basis == "explicit" and (name or act != law):
                    item["basis"] = "ambiguous"
                    break
    # "§ 3 und § 4 des X-Gesetzes": the name may cover the first one too.
    for left, right in zip(found[-2::-1], found[:0:-1]):
        gap = text[left["end"]:right["start"]]
        if (left["basis"] == "implied" and gap in (
                ", ", " und ", " oder ", " sowie ", " in Verbindung mit ")
                and right["basis"] != "implied"
                and (right["act"] != law or right["unresolved"])):
            left["basis"] = "ambiguous"
    for match in _DIRECTIVE.finditer(text):
        found.append({
            "act": None, "unresolved": match["act"],
            "section": "Art. " + match["article"], "detail": None, "range": False,
            "basis": "explicit", "start": match.start(), "end": match.end()})
    return sorted(found, key=lambda c: (c["start"], c["section"]))


def edges(record):
    text, rows = record["text_de"], []
    for item in citations(record["law"], text):
        before = text[:item["start"]]
        absatz = re.findall(r"(?m)^\((\d+[a-z]?)\)", before)
        last = before.rfind(f"({absatz[-1]})") if absatz else 0
        satz = re.findall(r"\[Satz (\d+)\]", before[max(last, 0):])
        act = item["act"]
        rows.append({
            "edge_id": f"{record['law']}:{record['version']}:{record['section']}"
                       f"#{item['start']}-{item['section'].replace(' ', '')}",
            "relation": "cites",
            "from": f"{record['law']} § {record['section']}",
            "from_absatz": absatz[-1] if absatz else None,
            "from_satz": satz[-1] if satz else None,
            "to": f"{act} § {item['section']}"
                  if act and item["basis"] != "ambiguous" else None,
            "unresolved_target": None if act and item["basis"] != "ambiguous"
            else f"{item['unresolved'] or 'act unclear'}: {item['section']}",
            "to_detail": item["detail"], "range": item["range"],
            "basis": item["basis"], "span": [item["start"], item["end"]],
            "quote": text[item["start"]:item["end"]],
            "text_sha256": record["text_sha256"], "method": METHOD,
            "status": "unverified"})
    return rows


def _read(path):
    return json.loads(path.read_text("utf-8"))


def provisions(root):
    return [_read(p) for p in sorted(Path(root).glob("law/*/*/*.json"))]


def newest(records):
    """Return the record retrieved last for each provision."""
    result = {}
    for record in sorted(records, key=lambda r: r["retrieved_at"]):
        result[record["law"], record["section"]] = record
    return result


def _graph_path(root, record):
    return (Path(root) / "graph" / record["law"] / record["version"]
            / f"{record['section']}.jsonl")


def _lines(rows):
    return "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)


def _case_files(root):
    return [_read(p) for p in sorted(Path(root).glob("graph/cases/*.json"))]


def _order(key):
    law, section = key
    number = re.match(r"\d+", section)[0]
    return law, int(number), section


def overview(root):
    records = newest(provisions(root))
    linked = {}
    for item in _case_files(root):
        for target in item["provisions"]:
            linked.setdefault(target, []).append(f"[{item['file_numbers'][0]}]({item['url']})")
    lines = ["# Stored provisions", "",
             "Generated by `python3 -m tools.graph rebuild`. Do not edit.", "",
             "| Provision | Heading | Version | Cites | Translations | Decisions |",
             "|---|---|---|---|---|---|"]
    for law, section in sorted(records, key=_order):
        record = records[law, section]
        languages = [f"[{lang}](../translations/{lang}/{law}/{section}.json)"
                     for lang in ("ru", "en")
                     if (Path(root) / "translations" / lang / law / f"{section}.json").exists()]
        targets = {e["to"] for e in edges(record) if e["to"]}
        name = f"{law} § {section}"
        lines.append(
            f"| [{name}]({law}/{record['version']}/{section}.json) | "
            f"{record['heading'].replace('|', '/')} | [{record['version']}]"
            f"({record['source_url']}) | {len(targets - {name})} | "
            f"{', '.join(languages)} | {', '.join(linked.get(name, []))} |")
    return "\n".join(lines) + "\n"


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, "utf-8")


def update(root, record=None):
    """Write the edges of one provision, if given, and the overview."""
    if record:
        _write(_graph_path(root, record), _lines(edges(record)))
    _write(Path(root) / "law/INDEX.md", overview(root))


def rebuild(root, check=False):
    """Rebuild derived files. With check, only return those that differ."""
    wanted = {_graph_path(root, r): _lines(edges(r)) for r in provisions(root)}
    wanted[Path(root) / "law/INDEX.md"] = overview(root)
    present = set(Path(root).glob("graph/*/*/*.jsonl"))
    differ = sorted(str(p) for p, text in wanted.items()
                    if not p.exists() or p.read_text("utf-8") != text)
    extra = sorted(str(p) for p in present - set(wanted))
    if not check:
        for path, text in wanted.items():
            _write(path, text)
        for path in extra:
            Path(path).unlink()
    return differ + extra


def related(root, law, section):
    records = newest(provisions(root))
    name = f"{law} § {section}"
    if (law, section) not in records:
        raise ValueError(f"{name} is not stored; run tools.law get first")
    outgoing, unresolved, incoming = {}, [], {}
    for record in records.values():
        for edge in edges(record):
            place = " ".join(filter(None, [
                edge["from_absatz"] and f"Abs. {edge['from_absatz']}",
                edge["from_satz"] and f"Satz {edge['from_satz']}"]))
            if edge["from"] == name and edge["to"] is None:
                unresolved.append({"at": place, "quote": edge["quote"]})
            elif edge["from"] == name and edge["to"] != name:
                outgoing.setdefault(edge["to"], []).append(
                    {"at": place, "quote": edge["quote"], "basis": edge["basis"]})
            elif edge["to"] == name and edge["from"] != name:
                incoming.setdefault(edge["from"], []).append(
                    {"at": place, "quote": edge["quote"]})
    stored = {f"{a} § {s}" for a, s in records}
    return {
        "provision": name,
        "cites": [{"to": to, "stored": to in stored, "places": places}
                  for to, places in outgoing.items()],
        "unresolved": unresolved,
        "cited_by_stored": [{"from": k, "places": v} for k, v in incoming.items()],
        "decisions": [c for c in _case_files(root) if name in c["provisions"]],
        "note": "Found by pattern in stored provisions only. Not complete."}


def link_case(root, decision, law, section):
    """Record that a decision you have read deals with a provision."""
    if (law, section) not in newest(provisions(root)):
        raise ValueError("provision is not stored; run tools.law get first")
    path = Path(root) / "graph/cases" / f"{decision['id']}.json"
    old = _read(path)["provisions"] if path.exists() else []
    record = {
        "id": decision["id"], "court": decision["gericht"],
        "date": decision["datum"], "file_numbers": decision["aktenzeichenListe"],
        "ecli": decision["ecli"], "url": decision["url"], "relation": "interprets",
        "provisions": sorted({*old, f"{law} § {section}"}), "status": "unverified"}
    _write(path, json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    update(root)
    return record


def search(root, query, limit=10):
    """Search stored texts and translations by word parts of 3+ letters."""
    words = [w for w in re.findall(r"\w+", query) if len(w) >= 3]
    if not words:
        raise ValueError("use at least one word of three letters")
    base = sqlite3.connect(":memory:")
    base.execute("CREATE VIRTUAL TABLE t USING fts5("
                 "name UNINDEXED, kind UNINDEXED, heading, body, tokenize='trigram')")
    records = newest(provisions(root))
    for (law, section), record in records.items():
        base.execute("INSERT INTO t VALUES (?,?,?,?)", (
            f"{law} § {section}", "de", record["heading"],
            record["text_de"] + "\n" + record["footnotes"]))
    for path in sorted(Path(root).glob("translations/*/*/*.json")):
        item = _read(path)
        base.execute("INSERT INTO t VALUES (?,?,?,?)", (
            f"{item['law']} § {item['section']}", item["language"], "", item["text"]))
    for joiner in (" AND ", " OR "):
        rows = base.execute(
            "SELECT name, kind, heading, snippet(t, 3, '', '', '…', 40) FROM t "
            "WHERE t MATCH ? ORDER BY bm25(t, 0, 0, 5, 1) LIMIT ?",
            (joiner.join(f'"{w}"' for w in words), limit)).fetchall()
        if rows:
            break
    return {"query": query, "match": "all words" if joiner == " AND " else "any word",
            "stored_provisions": len(records),
            "hits": [dict(zip(("provision", "language", "heading", "excerpt"), row))
                     for row in rows],
            "note": "Searches stored provisions only, not all German law."}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=".")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("related")
    command.add_argument("law")
    command.add_argument("section")
    command = commands.add_parser("search")
    command.add_argument("query")
    command = commands.add_parser("link-case")
    command.add_argument("id")
    command.add_argument("law")
    command.add_argument("section")
    command = commands.add_parser("rebuild")
    command.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "related":
            result = related(args.root, args.law, args.section)
        elif args.command == "search":
            result = search(args.root, args.query)
        elif args.command == "link-case":
            from tools.law import case
            result = link_case(args.root, case(args.root, args.id),
                               args.law, args.section)
        else:
            differ = rebuild(args.root, args.check)
            print(json.dumps({"outdated" if args.check else "updated": differ}))
            return 1 if args.check and differ else 0
    except (OSError, KeyError, ValueError, RuntimeError) as error:
        parser.error(f"{type(error).__name__}: {error}")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
