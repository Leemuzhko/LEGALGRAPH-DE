"""Synthetic archives only; the HTTP tests use a server on 127.0.0.1."""

from datetime import datetime, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
import zipfile

from tools.gii_sync import MANIFEST, RAW, fetch, load_manifest, read, sync
from tools.gii_ustg import DTD, LIMIT, MEMBER, WORK

try:
    import jsonschema
except ImportError:
    jsonschema = None

NOW = datetime(2025, 1, 1, tzinfo=timezone.utc)
SCHEMAS = Path(__file__).parent.parent / "schemas"


def archive(text):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as target:
        target.writestr(zipfile.ZipInfo(MEMBER), (
            f'{DTD}<dokumente doknr="{WORK}" builddate="20250101000000">'
            '<norm doknr="test19"><metadaten><enbez>§ 19</enbez></metadaten>'
            f'<textdaten><text><Content><P>{text}</P></Content></text>'
            '</textdaten></norm></dokumente>'))
    return stream.getvalue()


A, B = archive("Fiktiv A"), archive("Fiktiv B")


class SyncTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def sync(self, status, body=b"", **headers):
        def fetcher(url, conditions):
            self.conditions = conditions
            return status, headers, body
        return sync(self.root, fetcher, NOW)

    def raw(self, blob):
        return self.root / RAW / hashlib.sha256(blob).hexdigest()

    def test_new_unchanged_changed(self):
        self.assertEqual(self.sync(200, A, etag='"a"')["retrieval_status"], "new")
        self.assertEqual(self.conditions, {})
        self.assertEqual(self.sync(200, A, etag='"a"')["retrieval_status"], "unchanged")
        self.assertEqual(self.conditions, {"If-None-Match": '"a"'})
        self.assertEqual(self.sync(200, B)["retrieval_status"], "changed")
        self.assertEqual(self.raw(A).read_bytes(), A)
        self.assertEqual(self.raw(B).read_bytes(), B)
        self.assertEqual(len(load_manifest(self.root)), 3)

    def test_not_modified_keeps_snapshot_and_validators(self):
        first = self.sync(200, A, etag='"a"')
        second = self.sync(304)
        self.assertEqual(second["retrieval_status"], "unchanged")
        self.assertEqual(second["snapshot_id"], first["snapshot_id"])
        self.sync(304)
        self.assertEqual(self.conditions, {"If-None-Match": '"a"'})

    def test_failures_are_recorded_without_snapshot(self):
        self.sync(200, A)
        for status, expected in [(None, "unavailable"), (503, "unavailable"),
                                 (429, "rate-limited"), (404, "missing"),
                                 (302, "rejected"), (304, "rejected")]:
            with self.subTest(status=status):
                record = self.sync(status)
                self.assertEqual(record["retrieval_status"], expected)
                self.assertIsNone(record["digest"])
        result = read("19", self.root)
        self.assertEqual(result["last_check"]["retrieval_status"], "rejected")
        self.assertIn("Fiktiv A", result["anchor"]["original_xml"])

    def test_unexpected_bodies_are_not_stored(self):
        for body in (b"<html>maintenance</html>", b"", A[:-30], b"x" * (LIMIT + 1)):
            with self.subTest(size=len(body)):
                self.assertEqual(self.sync(200, body)["retrieval_status"], "rejected")
        self.assertFalse((self.root / RAW).exists())

    def test_missing_cache_is_fetched_again_without_conditions(self):
        self.sync(200, A, etag='"a"')
        self.raw(A).unlink()
        with self.assertRaisesRegex(ValueError, "run sync"):
            read("19", self.root)
        self.sync(200, A, etag='"a"')
        self.assertEqual(self.conditions, {})
        self.assertEqual(self.raw(A).read_bytes(), A)

    def test_damaged_cache_is_never_repaired_silently(self):
        self.sync(200, A)
        self.raw(A).chmod(0o644)
        self.raw(A).write_bytes(b"damaged")
        for action in (lambda: read("19", self.root), lambda: self.sync(200, A)):
            with self.assertRaisesRegex(ValueError, "does not match"):
                action()
        self.assertEqual(self.raw(A).read_bytes(), b"damaged")

    def test_damaged_manifest_is_an_error(self):
        self.sync(200, A)
        with (self.root / MANIFEST).open("a") as stream:
            stream.write("{\n")
        with self.assertRaises(ValueError):
            self.sync(200, B)

    def test_read_claims_no_validity(self):
        self.sync(200, A)
        version = read("19", self.root)["version"]
        self.assertEqual(version["status"], "unknown")
        self.assertIsNone(version["valid_from"])

    @unittest.skipIf(jsonschema is None, "jsonschema is not installed")
    def test_records_match_schemas(self):
        def validator(name):
            schema = json.loads((SCHEMAS / f"{name}.schema.json").read_text("utf-8"))
            jsonschema.Draft202012Validator.check_schema(schema)
            return jsonschema.Draft202012Validator(schema)

        self.sync(200, A, etag='"a"')
        self.sync(304)
        for status in (None, 429, 404, 302):
            self.sync(status)
        self.sync(200, b"no archive")
        for record in load_manifest(self.root):
            validator("snapshot").validate(record)
        self.assertFalse(validator("snapshot").is_valid(
            {**load_manifest(self.root)[0], "digest": None}))
        result = read("19", self.root)
        validator("anchor").validate(result["anchor"])
        validator("version").validate(result["version"])
        for claim in ({"status": "current"}, {"valid_from": "2025-01-01"}):
            self.assertFalse(validator("version").is_valid(
                {**result["version"], **claim}))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/ok")
            self.end_headers()
        elif self.path == "/short":
            self.send_response(200)
            self.send_header("Content-Length", "10")
            self.end_headers()
            self.wfile.write(b"half")
        elif self.headers.get("If-None-Match") == '"a"':
            self.send_response(304)
            self.end_headers()
        else:
            self.send_response(200)
            self.send_header("ETag", '"a"')
            self.end_headers()
            self.wfile.write(b"body")

    def log_message(self, *args):
        pass


class FetchTest(unittest.TestCase):
    def test_http(self):
        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            status, headers, body = fetch(base + "/ok", {})
            self.assertEqual((status, headers["etag"], body), (200, '"a"', b"body"))
            self.assertEqual(fetch(base + "/ok", {"If-None-Match": '"a"'})[0], 304)
            self.assertEqual(fetch(base + "/redirect", {})[0], 302)
            self.assertEqual(fetch(base + "/short", {}), (None, {}, b""))
        finally:
            server.shutdown()
            thread.join()
            server.server_close()
        self.assertEqual(fetch(base + "/ok", {}, 2), (None, {}, b""))


if __name__ == "__main__":
    unittest.main()
