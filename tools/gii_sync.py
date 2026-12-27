"""Manual snapshot sync for the GII UStG archive (Python 3.11+).

python3 -m tools.gii_sync sync
python3 -m tools.gii_sync read 19

`sync` makes one request to one fixed public URL. It stores accepted archives
unchanged under .cache/raw/de.gii/<sha256> and appends every attempt, failed
ones included, to .data/manifests/de.gii/ustg_1980.jsonl. "changed" means that
the archive bytes differ, not that the law changed. `read` works offline and
never derives a period of validity from a snapshot.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import http.client
import json
import os
from pathlib import Path
import sys
import tempfile
import urllib.error
import urllib.request

from tools.gii_ustg import ARCHIVE_ERRORS, LIMIT, WORK, extract, parse

SOURCE = "de.gii"
SLUG = "ustg_1980"
URL = f"https://www.gesetze-im-internet.de/{SLUG}/xml.zip"
SCHEMA_VERSION = "0.1-draft"
MANIFEST = Path(".data/manifests") / SOURCE / f"{SLUG}.jsonl"
RAW = Path(".cache/raw") / SOURCE
CHECKED = ("new", "changed", "unchanged")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(url, conditions, timeout=30, limit=LIMIT):
    """Return (HTTP status or None, lower-case headers, body)."""
    request = urllib.request.Request(url, headers=conditions)
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(request, timeout=timeout) as response:
            headers = {k.lower(): v for k, v in response.headers.items()}
            body = response.read(limit + 1)
            # A bounded read() does not report a body that was cut short.
            length = headers.get("content-length", "")
            if len(body) <= limit and length.isdigit() and int(length) != len(body):
                return None, {}, b""
            return response.status, headers, body
    except urllib.error.HTTPError as error:
        with error:
            return error.code, {k.lower(): v for k, v in error.headers.items()}, b""
    except (OSError, http.client.HTTPException):
        return None, {}, b""


def load_manifest(root):
    """Return all recorded attempts, oldest first. A damaged line is an error."""
    path = Path(root) / MANIFEST
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text("utf-8").splitlines()]


def _last_snapshot(records):
    return next((r for r in reversed(records) if r["digest"]), None)


def _read_raw(root, digest):
    """Return the cached bytes, or None if absent. Never repair silently."""
    try:
        blob = (Path(root) / RAW / digest).read_bytes()
    except FileNotFoundError:
        return None
    if hashlib.sha256(blob).hexdigest() != digest:
        raise ValueError(f"cached snapshot {digest} does not match its digest")
    return blob


def _store_raw(root, digest, blob):
    if _read_raw(root, digest) is not None:
        return
    folder = Path(root) / RAW
    folder.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=folder, prefix=".partial-")
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(blob)
        os.chmod(temporary, 0o444)
        os.replace(temporary, folder / digest)
    except BaseException:
        os.unlink(temporary)
        raise


def _failure(status):
    if status in (404, 410):
        return "missing"
    if status == 429:
        return "rate-limited"
    if status is None or status >= 500:
        return "unavailable"
    return "rejected"


def sync(root=".", fetcher=fetch, now=None):
    """Check the source once, append the attempt to the manifest, return it."""
    previous = _last_snapshot(load_manifest(root))
    conditions = {}
    if previous and _read_raw(root, previous["digest"]) is not None:
        for header, key in (("If-None-Match", "etag"),
                            ("If-Modified-Since", "last_modified")):
            if previous[key]:
                conditions[header] = previous[key]
    observed_at = (now or datetime.now(timezone.utc)).astimezone(
        timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    status, headers, body = fetcher(URL, conditions)

    record = {
        "schema_version": SCHEMA_VERSION, "snapshot_id": None,
        "source_id": SOURCE, "work_id": WORK, "retrieved_url": URL,
        "observed_at": observed_at, "retrieval_status": None,
        "http_status": status, "media_type": headers.get("content-type"),
        "etag": headers.get("etag"),
        "last_modified": headers.get("last-modified"),
        "retry_after": headers.get("retry-after"),
        "hash_algorithm": "sha256", "digest": None, "raw_ref": None,
        "xml_sha256": None, "builddate": None, "detail": None,
    }
    if status == 304 and conditions:
        record["retrieval_status"] = "unchanged"
        for key in ("snapshot_id", "digest", "raw_ref", "xml_sha256",
                    "builddate"):
            record[key] = previous[key]
        for key in ("media_type", "etag", "last_modified"):
            record[key] = record[key] or previous[key]
    elif status == 200:
        digest = hashlib.sha256(body).hexdigest()
        try:
            tree, xml_digest = parse(body, digest)
        except ARCHIVE_ERRORS as error:
            record.update(retrieval_status="rejected", detail=str(error))
        else:
            _store_raw(root, digest, body)
            record.update(
                retrieval_status=("new" if not previous else "unchanged"
                                  if previous["digest"] == digest else "changed"),
                snapshot_id=f"{SOURCE}:{SLUG}:{digest}", digest=digest,
                raw_ref=(RAW / digest).as_posix(), xml_sha256=xml_digest,
                builddate=tree.get("builddate"))
    else:
        record["retrieval_status"] = _failure(status)

    path = Path(root) / MANIFEST
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def read(section, root="."):
    """Return version and anchor records from the last accepted snapshot."""
    records = load_manifest(root)
    snapshot = _last_snapshot(records)
    blob = snapshot and _read_raw(root, snapshot["digest"])
    if not blob:
        raise ValueError("no local snapshot; run sync first")
    found = extract(blob, section, snapshot["digest"], snapshot["observed_at"])
    version_id = f"{SOURCE}:{WORK}:{snapshot['digest']}"
    return {
        "last_check": {key: records[-1][key]
                       for key in ("observed_at", "retrieval_status")},
        "version": {
            "schema_version": SCHEMA_VERSION, "version_id": version_id,
            "work_id": WORK, "snapshot_id": snapshot["snapshot_id"],
            "published_on": None, "valid_from": None, "valid_to": None,
            "applicable_from": None, "applicable_to": None,
            "status": "unknown", "version_evidence_refs": [],
            "uncertainty": "A snapshot alone does not establish validity.",
        },
        "anchor": {
            "schema_version": SCHEMA_VERSION,
            "anchor_id": f"{version_id}#{found['source_anchor']}",
            "version_id": version_id, "section_path": [found["section"]],
            "parent_anchor_id": None, "source_selector": found["source_anchor"],
            "original_xml": found["norm_xml"],
            "normalization_revision": found["normalization_revision"],
            "normalization_status": "unreviewed",
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="directory for local data")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("sync", help="check the source once")
    commands.add_parser("read", help="read a section offline").add_argument("section")
    args = parser.parse_args(argv)
    try:
        result = sync(args.root) if args.command == "sync" else read(
            args.section, args.root)
    except (OSError, KeyError, *ARCHIVE_ERRORS) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False))
    return 0 if args.command == "read" or result["retrieval_status"] in CHECKED else 3


if __name__ == "__main__":
    sys.exit(main())
