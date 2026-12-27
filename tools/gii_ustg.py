"""Offline GII UStG snapshot reader (Python 3.11+).

python3 -m tools.gii_ustg .cache/raw/ustg.zip 19 --sha256 DIGEST --observed-at 2026-12-26T15:31:51Z

Supply the original retrieval timestamp and ZIP digest from a trusted local
manifest. These inputs establish neither authenticity nor legal coverage.
The normalized XML fragment preserves lists and footnotes for later analysis.
"""

import argparse
from datetime import datetime
import hashlib
import io
import json
import re
import xml.etree.ElementTree as ET
import zipfile
import zlib

WORK = "BJNR119530979"
MEMBER = WORK + ".xml"
DTD = '<!DOCTYPE dokumente SYSTEM "https://www.gesetze-im-internet.de/dtd/1.01/gii-norm.dtd">'
LIMIT = 2 ** 20


# Everything a damaged or unexpected archive can raise.
ARCHIVE_ERRORS = (ValueError, RuntimeError, ET.ParseError, zipfile.BadZipFile,
                  zlib.error, EOFError, RecursionError)


def parse(blob, digest, work=WORK, limit=LIMIT):
    """Check a pinned archive and return (XML root, XML digest).

    With work=None any single act is accepted, with images beside the XML.
    """
    if len(blob) > limit or hashlib.sha256(blob).hexdigest() != digest:
        raise ValueError("archive too large or digest mismatch")
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        names = archive.namelist()
        if work is None:
            names = [name for name in names if name.endswith(".xml")]
            if len(names) != 1:
                raise ValueError("expected one XML member")
            work = names[0].removesuffix(".xml")
        elif names != [work + ".xml"]:
            raise ValueError("expected one UStG XML member")
        info = archive.getinfo(names[0])
        if info.file_size > 4 * limit or info.compress_type not in (
            zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED
        ):
            raise ValueError("unsupported compression or XML size")
        xml = archive.read(info)

    # Decode strictly before checking declarations. Never load the GII DTD.
    source = xml.decode("utf-8")
    if DTD in source:
        prefix, _, rest = source.partition(DTD)
        if not re.fullmatch(r'\s*(?:<\?xml [^<>]*\?>)?\s*', prefix):
            raise ValueError("unexpected DTD location")
        source = prefix + rest
    if "\x00" in source or "<!DOCTYPE" in source or "<!ENTITY" in source:
        raise ValueError("unsafe XML declaration")
    root = ET.fromstring(source)
    if root.tag != "dokumente" or root.get("doknr") != work:
        raise ValueError("unexpected work")
    return root, hashlib.sha256(xml).hexdigest()


def extract(blob, section, digest, observed_at):
    if datetime.fromisoformat(observed_at).tzinfo is None:
        raise ValueError("retrieval timezone required")
    if not re.fullmatch(r"[1-9][0-9]*[a-z]*", section):
        raise ValueError("expected a section number such as 19a")
    root, xml_digest = parse(blob, digest)
    label = "§ " + section
    hits = [n for n in root.findall("norm")
            if n.findtext("metadaten/enbez") == label]
    if len(hits) != 1:
        raise ValueError("missing or ambiguous section")
    norm = hits[0]
    anchor = norm.get("doknr")
    body = norm.find("textdaten/text/Content")
    if not anchor or sum(n.get("doknr") == anchor for n in root) != 1:
        raise ValueError("missing or ambiguous anchor")
    if body is None or not "".join(body.itertext()).strip():
        raise ValueError("missing section body")
    return {
        "source_id": "de.gii", "work_id": WORK, "section": label,
        "retrieved_url": "https://www.gesetze-im-internet.de/ustg_1980/xml.zip",
        "observed_at": observed_at, "zip_sha256": digest, "member": MEMBER,
        "xml_sha256": xml_digest,
        "source_anchor": anchor, "snapshot_anchor": f"{digest}#{anchor}",
        "builddate": root.get("builddate"), "version_status": "version unverified",
        "normalization_revision": 1,
        "norm_xml": ET.tostring(norm, encoding="unicode"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    parser.add_argument("section")
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--observed-at", required=True)
    args = parser.parse_args()
    try:
        with open(args.archive, "rb") as stream:
            record = extract(stream.read(LIMIT + 1), args.section,
                             args.sha256, args.observed_at)
    except (OSError, *ARCHIVE_ERRORS) as error:
        parser.error(str(error))
    print(json.dumps(record, ensure_ascii=False))


if __name__ == "__main__":
    main()
