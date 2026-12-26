import hashlib
import io
import unittest
import zipfile

from tools.gii_ustg import DTD, MEMBER, WORK, extract


def norm(number):
    return (f'<norm doknr="test{number}"><metadaten><enbez>§ {number}</enbez>'
            '</metadaten><textdaten><text><Content><P>Test<DL><DT>1</DT>'
            '<DD>Eintrag</DD></DL></P></Content></text></textdaten></norm>')


def read(content, declaration=DTD, name=MEMBER, digest=None):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(name, f'{declaration}<dokumente doknr="{WORK}">'
                               f'{content}</dokumente>')
    blob = stream.getvalue()
    return extract(blob, "19", digest or hashlib.sha256(blob).hexdigest(),
                   "2025-01-01T00:00:00Z")


class SnapshotTest(unittest.TestCase):
    def test_exact_and_structured(self):
        record = read(norm("19a") + norm("19") + norm("27"))
        self.assertEqual(record["source_anchor"], "test19")
        self.assertIn("<DD>Eintrag</DD>", record["norm_xml"])
        self.assertEqual(record["version_status"], "version unverified")

    def test_missing_duplicate_empty(self):
        for value in (norm("19a"), norm("19") * 2, norm("19").replace("Content", "X")):
            with self.assertRaises(ValueError):
                read(value)

    def test_external_and_internal_entities(self):
        for entity in ('SYSTEM "https://example.invalid/"', '"expanded"'):
            with self.assertRaisesRegex(ValueError, "unsafe XML"):
                read(norm("19"), f'<!DOCTYPE dokumente [<!ENTITY x {entity}>]>')

    def test_archive_guards(self):
        for options in ({"name": "../" + MEMBER}, {"digest": "0"*64}):
            with self.assertRaises(ValueError):
                read(norm("19"), **options)
        with self.assertRaisesRegex(ValueError, "XML size"):
            read(" " * 4200000)
