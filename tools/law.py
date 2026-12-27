"""Look up German federal law and court decisions (Python 3.11+).

python3 -m tools.law get UStG 19 [--date 2025-06-30]
python3 -m tools.law cases "Kleinunternehmer Option" --court BFH
python3 -m tools.law case STRE201310305 [--full]
python3 -m tools.law translation UStG 19 ru [--save draft.md]
python3 -m tools.law import-gii EStG estg.zip 4
python3 -m tools.law refresh

`get` asks NeuRIS first and Gesetze im Internet (GII) second. The provision is
saved under law/, one file per version; stored versions are never overwritten.
Originals and decisions stay in .cache/, which is not committed. Both sources
offer only the current consolidated text. Send legal terms only, never facts
that identify a person.
"""

import argparse
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote, urlencode
import xml.etree.ElementTree as ET

from tools.gii_sync import fetch
from tools import graph
from tools.gii_ustg import ARCHIVE_ERRORS, parse

NEURIS = "https://testphase.rechtsinformationen.bund.de"
GII = "https://www.gesetze-im-internet.de"
GII_SLUGS = {"UStG": "ustg_1980", "UStDV": "ustdv_1980", "EStG": "estg",
             "EStDV": "estdv_1955", "AO": "ao_1977", "GewStG": "gewstg",
             "HGB": "hgb", "BGB": "bgb"}
LIMIT = 16 * 2 ** 20
KNOWN_TAGS = {
    "article", "num", "heading", "paragraph", "content", "p", "marker",
    "blockList", "item", "Content", "P", "DL", "DT", "DD", "LA", "BR",
    "i", "b", "u", "sub", "sup", "ref", "span", "I", "B", "U", "SUB", "SUP",
    "SP", "NB", "F"}


class Unavailable(Exception):
    """The source could not be checked. This says nothing about the law."""


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _get(url, fetcher):
    status, _, body = fetcher(url, {}, limit=LIMIT)
    if status != 200:
        raise Unavailable(f"{url}: HTTP {status or 'connection failed'}")
    if len(body) > LIMIT:
        raise ValueError(f"{url}: response too large")
    return body


def _cache(root, name, blob):
    path = Path(root) / ".cache/raw" / name / _sha(blob)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(blob)


def _name(element):
    return element.tag.rpartition("}")[2]


def _clean(text):
    lines = (re.sub(r"\s+", " ", line).strip() for line in text.split("\n"))
    return "\n".join(line for line in lines if line)


def _flat(text):
    return re.sub(r"\s+", " ", text or "")


def render_neuris(article):
    """Return text with one line per block and official sentence numbers."""
    out = []
    # A sentence can run through a list, so the count belongs to the Absatz.
    state = {"number": 0, "open": False}

    def text(value):
        value = _flat(value)
        if not value:
            return
        if value.strip() and not state["open"]:
            state["number"] += 1
            state["open"] = True
            out.append(f" [Satz {state['number']}] ")
        out.append(value)

    def walk(node):
        kind = _name(node)
        if kind == "heading":
            return
        if kind == "num":
            out.append("\n" + _flat("".join(node.itertext())) + " ")
            return
        if kind == "paragraph":
            state.update(number=0, open=False)
        if kind == "marker" and node.get("refersTo") == "satzende":
            state["open"] = False
        if kind == "p":
            out.append(" " if out and re.search(r"\n\S+ $", out[-1]) else "\n")
        text(node.text)
        for child in node:
            walk(child)
            text(child.tail)

    for child in article:
        if _name(child) != "num":
            walk(child)
    return _clean("".join(out))


def render_gii(content):
    out = []

    def walk(node):
        if node.tag in ("P", "DT", "BR", "row"):
            out.append("\n")
        if node.tag == "SUP" and node.get("class") == "Rec":
            out.append(f" [Satz {_flat(node.text).strip()}] ")
        else:
            out.append(("^" if node.tag == "SUP" else "") + _flat(node.text))
        for child in node:
            walk(child)
            out.append({"DT": " ", "entry": " ", "DL": "\n"}.get(child.tag, ""))
            out.append(_flat(child.tail))

    walk(content)
    return _clean("".join(out))


def _parse_xml(blob):
    source = blob.decode("utf-8")
    if "<!DOCTYPE" in source or "<!ENTITY" in source:
        raise ValueError("unsafe XML declaration")
    return ET.fromstring(source)


def _unhandled(node):
    return sorted({_name(child) for child in node.iter()} - KNOWN_TAGS)


def from_neuris(root, law, section, fetcher):
    """Return (article record, notices), or None if NeuRIS lacks the law."""
    query = urlencode({"searchTerm": law, "size": 100})
    found = json.loads(_get(f"{NEURIS}/v1/legislation?{query}", fetcher))
    # "UStG 1980" and "EStDV 1955" are abbreviations with a year.
    hits = [m["item"] for m in found["member"]
            if re.fullmatch(re.escape(law) + r"( \d{4})?",
                            m["item"]["abbreviation"] or "")]
    if not hits:
        return None
    if len(hits) > 1:
        raise ValueError(f"ambiguous abbreviation {law}: "
                         + ", ".join(h["legislationIdentifier"] for h in hits))
    detail = json.loads(_get(NEURIS + hits[0]["@id"], fetcher))
    files = [e["contentUrl"] for e in hits[0]["encoding"]
             if e["encodingFormat"] == "application/xml"]
    if len(files) != 1:
        raise ValueError("expected one XML file")
    blob = _get(NEURIS + files[0], fetcher)
    _cache(root, "de.neuris", blob)
    articles = [a for a in _parse_xml(blob).iter() if _name(a) == "article"
                and any(_name(c) == "num" and _flat("".join(c.itertext())).strip()
                        == f"§ {section}" for c in a)]
    if len(articles) != 1:
        raise ValueError(f"§ {section} {law}: missing or ambiguous")
    article = articles[0]
    eli = hits[0]["legislationIdentifier"]
    match = re.fullmatch(r".*/(\d{4}-\d{2}-\d{2})/(\d+)/deu", eli)
    released = re.search(r"/deu/(\d{4}-\d{2}-\d{2})/", files[0])
    if not match or not released:
        raise ValueError(f"unexpected version identifier {eli}")
    headings = [_flat("".join(c.itertext())).strip() for c in article
                if _name(c) == "heading"]
    record = {
        "source_id": "de.neuris",
        "version": f"neuris-{match[1]}-{match[2]}-{released[1]}",
        "version_date": match[1], "external_id": eli,
        "source_url": f"{NEURIS}{files[0].removesuffix('.xml')}/"
                      f"{article.get('eId')}.html",
        "source_sha256": _sha(blob),
        "heading": " ".join(headings), "text_de": render_neuris(article),
        "footnotes": "", "unhandled_tags": _unhandled(article),
    }
    return record, [*(detail.get("standangabe") or []),
                    *(detail.get("standDerDokumentarischenBearbeitung") or [])]


def from_gii(law, section, blob):
    """Return (article record, notices) from one GII archive."""
    tree, _ = parse(blob, _sha(blob), work=None, limit=LIMIT)
    norms = tree.findall("norm")
    names = {n.findtext(f"metadaten/{key}") or "" for n in norms[:1]
             for key in ("jurabk", "amtabk")}
    if not any(re.fullmatch(re.escape(law) + r"( \d{4})?", n) for n in names):
        raise ValueError(f"archive holds {sorted(names)}, not {law}")
    hits = [n for n in norms if n.findtext("metadaten/enbez") == f"§ {section}"]
    if len(hits) != 1:
        raise ValueError(f"§ {section} {law}: missing or ambiguous")
    content = hits[0].find("textdaten/text/Content")
    if content is None or not "".join(content.itertext()).strip():
        raise ValueError(f"§ {section} {law}: no text")
    # The build date changes without any change to the law.
    stable = re.sub(rb' builddate="\d*"', b"", ET.tostring(tree, "utf-8"))
    notes = hits[0].find("textdaten/fussnoten")
    slug = GII_SLUGS.get(law)
    record = {
        "source_id": "de.gii", "version": f"gii-{_sha(stable)[:12]}",
        "version_date": None, "external_id": hits[0].get("doknr"),
        "source_url": f"{GII}/{slug}/__{section}.html" if slug else GII,
        "source_sha256": _sha(blob),
        "heading": _flat(hits[0].findtext("metadaten/titel")).strip(),
        "text_de": render_gii(content),
        "footnotes": render_gii(notes) if notes is not None else "",
        "unhandled_tags": _unhandled(content),
    }
    notices = [_flat(c.text).strip() for c in
               norms[0].findall("metadaten/standangabe/standkommentar")]
    return record, notices


def warnings_for(record, notices, day):
    """Say why the stored text may not be the law on the given day."""
    found = []
    for notice in notices:
        if "noch nicht berücksichtigt" not in notice:
            continue
        start = re.search(r"mWv (\d{1,2})\.(\d{1,2})\.(\d{4})", notice)
        if not start or date(*map(int, start.groups()[::-1])) <= day:
            found.append("Amendment to this act not yet in the text: " + notice)
    if record["version_date"] is None:
        found.append("The source gives no start date for this version. "
                     "Validity on the requested day is unverified.")
    elif day < date.fromisoformat(record["version_date"]):
        found.append(f"This version dates from {record['version_date']}, after "
                     "the requested day. Do not use it for that day.")
    if day > date.today():
        found.append("The requested day is in the future.")
    if record["unhandled_tags"]:
        found.append("Check the source: layout may be lost in "
                     + ", ".join(record["unhandled_tags"]))
    return found


def _dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")


def _folder(root, law):
    if not re.fullmatch(r"[A-Za-zÄÖÜäöüß][\wÄÖÜäöüß-]*", law):
        raise ValueError("expected an abbreviation such as UStG")
    return Path(root) / "law" / law


def _section(value):
    if not re.fullmatch(r"[1-9][0-9]*[a-z]*", value):
        raise ValueError("expected a section number such as 19a")
    return value


def _store(root, law, section, record, notices, retrieved_at):
    folder = _folder(root, law)
    path = folder / record["version"] / f"{section}.json"
    record = {"law": law, "section": section, **record,
              "text_sha256": _sha(record["text_de"].encode()),
              "retrieved_at": retrieved_at}
    if path.exists():
        stored = json.loads(path.read_text("utf-8"))
        if stored["text_sha256"] != record["text_sha256"]:
            raise ValueError(f"{path}: text differs within one version; review it")
        record = stored
    else:
        _dump(path, record)
    _dump(folder / "status.json", {
        "version": record["version"], "checked_on": retrieved_at[:10],
        "notices": notices})
    graph.update(root, record)
    return record


def stored(root, law, section):
    """Return (record, status) of the copy retrieved last, or None."""
    folder = _folder(root, law)
    copies = [json.loads(path.read_text("utf-8"))
              for path in folder.glob(f"*/{section}.json")]
    if not copies:
        return None
    return (max(copies, key=lambda r: r["retrieved_at"]),
            json.loads((folder / "status.json").read_text("utf-8")))


def terms_in(root, text):
    """Return the glossary entries whose German term occurs in the text."""
    path = Path(root) / "glossary/terms.json"
    if not path.exists():
        return []
    return [term for term in json.loads(path.read_text("utf-8"))["terms"]
            if any(re.search(r"\b" + re.escape(form), text, re.IGNORECASE)
                   for form in term["forms"])]


def _figures(text):
    text = re.sub(r"(?<=\d)[ \u00a0\u202f.](?=\d{3}\b)", "", text)
    return sorted(re.findall(r"\d+[a-z]?(?![a-zа-я])", text))


def compare(german, translated):
    """Return losses that show without understanding the text."""
    problems = []
    marks = r"(?m)^(?:\(\d+[a-z]?\)|\d+[a-z]?\.|[a-z]{1,2}\))|\[Satz \d+\]"
    if re.findall(marks, german) != re.findall(marks, translated):
        problems.append("numbering or [Satz n] marks differ")
    left, right = _figures(german), _figures(translated)
    if left != right:
        missing, added = list(left), []
        for item in right:
            missing.remove(item) if item in missing else added.append(item)
        problems.append(f"figures or references differ: missing {missing}, added {added}")
    if german.count("§") != translated.count("§"):
        problems.append("number of § signs differs")
    return problems


def get(root, law, section, day=None, fetcher=fetch):
    _section(section)
    _folder(root, law)
    now, day = _now(), day or date.today()
    problems, found = [], None
    try:
        found = from_neuris(root, law, section, fetcher)
        if found is None:
            problems.append(f"NeuRIS does not hold {law}")
    except Unavailable as error:
        problems.append(str(error))
    if found is None and law in GII_SLUGS:
        try:
            blob = _get(f"{GII}/{GII_SLUGS[law]}/xml.zip", fetcher)
            found = from_gii(law, section, blob)
            _cache(root, "de.gii", blob)
        except Unavailable as error:
            problems.append(str(error))
    if found:
        record, notices = found
        record = _store(root, law, section, record, notices, now)
        check = {"status": "checked", "checked_on": now[:10]}
    else:
        saved = stored(root, law, section)
        if saved is None:
            if law in GII_SLUGS:
                problems.append(
                    "Next: let a web-fetch agent save the archive and use import-gii. "
                    "On HTTP 503 wait some minutes and try once more. If only HTML pages "
                    "open, pending amendments are not shown there: search the "
                    "Bundesgesetzblatt for them and say that the version is unverified")
            raise Unavailable("; ".join(problems))
        record, status = saved
        notices = status["notices"]
        if record["version"] != status["version"]:
            problems.append(f"A newer version of {law} is known: {status['version']}")
        check = {"status": "not checked, stored copy",
                 "checked_on": status["checked_on"], "problems": problems}
    return {"check": check, "requested_day": day.isoformat(),
            "warnings": warnings_for(record, notices, day),
            "notices": notices, "provision": record,
            "terms": terms_in(root, record["text_de"])}


def refresh(root, fetcher=fetch):
    """Check every stored provision again. Report what is new or failed."""
    pages = {}

    def once(url, conditions, limit=None):
        if url not in pages:
            pages[url] = fetcher(url, conditions, limit=limit)
        return pages[url]

    changed, unavailable, failed, checked = [], [], [], 0
    for (law, section), old in sorted(graph.newest(graph.provisions(root)).items()):
        path = _folder(root, law) / "status.json"
        before = path.read_text("utf-8")
        try:
            result = get(root, law, section, fetcher=once)
        except (Unavailable, KeyError, *ARCHIVE_ERRORS) as error:
            failed.append(f"{law} § {section}: {error}")
            continue
        if result["check"]["status"] != "checked":
            unavailable.append(f"{law} § {section}: " + "; ".join(result["check"]["problems"]))
            continue
        checked += 1
        new, was = result["provision"], json.loads(before)
        if new["text_sha256"] != old["text_sha256"]:
            changed.append(f"{law} § {section}: new text in {new['version']}")
        elif new["version"] != old["version"]:
            changed.append(f"{law} § {section}: same text in {new['version']}")
        if was["notices"] != result["notices"]:
            changed.append(f"{law}: new notices from the source")
        elif was["version"] == new["version"]:
            # Do not record a check that found nothing new.
            path.write_text(before, "utf-8")
    return {"checked": checked, "changed": changed,
            "unavailable": unavailable, "failed": failed}


def cases(term, court=None, since=None, size=10, fetcher=fetch):
    query = {"searchTerm": term, "size": size}
    if court:
        query["court"] = court
    if since:
        query["dateFrom"] = since
    found = json.loads(_get(f"{NEURIS}/v1/rechtsprechung?{urlencode(query)}", fetcher))
    return {
        "total": found["totalItems"],
        "note": "Search hits only. Read the decision before you cite it.",
        "decisions": [{
            "id": item["documentNumber"], "court": item["courtName"],
            "type": item["documentType"], "date": item["decisionDate"],
            "file_numbers": item["fileNumbers"], "ecli": item["ecli"],
            "title": item["titleLine"],
            "url": f"{NEURIS}/v1/rechtsprechung/{item['documentNumber']}.html",
            "matches": [re.sub(r"</?mark>", "", m["text"])
                        for m in hit["textMatches"][:3]],
        } for hit in found["member"] for item in [hit["item"]]],
    }


def case(root, number, full=False, fetcher=fetch):
    if not re.fullmatch(r"[A-Z0-9]+", number):
        raise ValueError("expected a document number such as STRE201310305")
    blob = _get(f"{NEURIS}/v1/rechtsprechung/{quote(number)}", fetcher)
    _cache(root, "de.neuris", blob)
    data = json.loads(blob)
    keys = ["kurztitel", "ecli", "gericht", "spruchkoerper", "datum",
            "aktenzeichenListe", "titelzeile", "leitsatz", "orientierungssatz",
            "tenor", "normenkette", "vorgehendeEntscheidungen",
            "nachgehendeEntscheidungen"]
    if full:
        keys += ["tatbestand", "entscheidungsgruende", "gruende",
                 "abweichendeMeinung"]
    return {"id": number, "url": f"{NEURIS}/v1/rechtsprechung/{number}.html",
            "retrieved_at": _now(), "sha256": _sha(blob),
            **{key: data.get(key) for key in keys}}


def translation(root, law, section, language, save=None):
    """Read a translation, or save one bound to the stored German text."""
    if language not in ("ru", "en"):
        raise ValueError("expected ru or en")
    saved = stored(root, law, _section(section))
    if saved is None:
        raise ValueError("no stored German text; run get first")
    record = saved[0]
    path = Path(root) / "translations" / language / law / f"{section}.json"
    if save is not None:
        if not save.strip():
            raise ValueError("empty translation")
        problems = compare(record["text_de"], save)
        lost = [term["de"] for term in terms_in(root, record["text_de"])
                if term["de"] != "Umsatzsteuer" and not any(
                    form.lower() in save.lower() for form in term["forms"])]
        if lost:
            problems.append("German term not given in the translation: " + ", ".join(lost))
        if problems:
            raise ValueError("translation not saved; " + "; ".join(problems))
        _dump(path, {
            "law": law, "section": section, "language": language,
            "source_version": record["version"], "source_url": record["source_url"],
            "source_text_sha256": record["text_sha256"], "translated_at": _now(),
            "method": "machine", "review_status": "draft, not reviewed",
            "notice": "Unofficial translation. Only the German text is authoritative.",
            "text": save.strip()})
        graph.update(root)
    if not path.exists():
        return {"status": "missing", "path": str(path)}
    data = json.loads(path.read_text("utf-8"))
    current = data["source_text_sha256"] == record["text_sha256"]
    return {"status": "matches the stored text" if current else "stale", **data}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=".")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("get")
    command.add_argument("law")
    command.add_argument("section")
    command.add_argument("--date", type=date.fromisoformat)
    command = commands.add_parser("cases")
    command.add_argument("term")
    command.add_argument("--court")
    command.add_argument("--since", help="earliest decision date, YYYY-MM-DD")
    command.add_argument("--size", type=int, default=10)
    command = commands.add_parser("case")
    command.add_argument("id")
    command.add_argument("--full", action="store_true")
    command = commands.add_parser("translation")
    command.add_argument("law")
    command.add_argument("section")
    command.add_argument("language")
    command.add_argument("--save", help="text file with the translation")
    commands.add_parser("refresh", help="check all stored provisions again")
    command = commands.add_parser(
        "import-gii", help="store sections from a GII archive you downloaded")
    command.add_argument("law")
    command.add_argument("archive")
    command.add_argument("sections", nargs="+", metavar="section")
    args = parser.parse_args(argv)
    try:
        if args.command == "get":
            result = get(args.root, args.law, args.section, args.date)
        elif args.command == "refresh":
            result = refresh(args.root)
        elif args.command == "cases":
            result = cases(args.term, args.court, args.since, args.size)
        elif args.command == "case":
            result = case(args.root, args.id, args.full)
        elif args.command == "translation":
            text = Path(args.save).read_text("utf-8") if args.save else None
            result = translation(args.root, args.law, args.section,
                                 args.language, text)
        else:
            blob = Path(args.archive).read_bytes()
            found = [(section, *from_gii(args.law, _section(section), blob))
                     for section in args.sections]
            _cache(args.root, "de.gii", blob)
            # The archive is as old as the file, not as this command.
            saved_at = datetime.fromtimestamp(
                Path(args.archive).stat().st_mtime, timezone.utc)
            stamp = saved_at.isoformat().replace("+00:00", "Z")
            records = [_store(args.root, args.law, section, record, notices, stamp)
                       for section, record, notices in found]
            notices = found[0][2]
            result = {"warnings": warnings_for(records[0], notices, date.today()),
                      "notices": notices, "provisions": records}
    except Unavailable as error:
        print(json.dumps({"status": "unavailable", "detail": str(error)},
                         ensure_ascii=False))
        return 3
    except (OSError, KeyError, *ARCHIVE_ERRORS) as error:
        parser.error(f"{type(error).__name__}: {error}")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
