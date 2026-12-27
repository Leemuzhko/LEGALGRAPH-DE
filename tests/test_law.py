"""Synthetic sources only; no network access."""

from contextlib import redirect_stdout
from datetime import date
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
import zipfile

from tools.law import NEURIS, Unavailable, case, cases, compare, from_gii, get, main, translation

DAY = date(2025, 6, 1)
WORK = "eli/bund/bgbl-1/2000/s1"
PENDING = "Änderung durch Art. 1 G v. 1.5.2025 mWv {} noch nicht berücksichtigt"


def article(text):
    return ('<a:act xmlns:a="urn:x"><a:article eId="art-z19"><a:num>§ 19</a:num>'
            "<a:heading>Titel</a:heading><a:paragraph><a:num>(1)</a:num>"
            f"<a:content><a:p>{text}</a:p><a:blockList><a:item><a:num>1.</a:num>"
            '<a:p>Eintrag.<a:marker refersTo="satzende"/></a:p></a:item></a:blockList>'
            '<a:p>Danach.<a:marker refersTo="satzende"/></a:p></a:content>'
            "</a:paragraph></a:article></a:act>").encode()


class Source:
    """Stands in for NeuRIS and GII."""

    def __init__(self, start="2025-01-01", text="Fiktiv, wenn", law="TestG",
                 notices=(), gii=None):
        version = f"{WORK}/{start}/1/deu"
        file = f"/v1/legislation/{version}/2025-02-01/regelungstext-1.xml"
        item = {"@id": f"/v1/legislation/{version}", "abbreviation": law,
                "legislationIdentifier": version,
                "encoding": [{"encodingFormat": "application/xml", "contentUrl": file}]}
        self.pages = {
            NEURIS + item["@id"]: json.dumps({
                "standangabe": ["Stand"],
                "standDerDokumentarischenBearbeitung": list(notices)}).encode(),
            NEURIS + file: article(text)}
        self.search = json.dumps({"member": [{"item": item}]}).encode()
        self.gii = gii

    def __call__(self, url, conditions, limit=None):
        if "/v1/legislation?" in url:
            return 200, {}, self.search
        if url.endswith("/xml.zip"):
            return (200, {}, self.gii) if self.gii else (None, {}, b"")
        return (200, {}, self.pages[url]) if url in self.pages else (404, {}, b"")


def offline(url, conditions, limit=None):
    return None, {}, b""


def gii_archive(build="20250101", law="EStG"):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as target:
        target.writestr("BJNR1.xml", (
            f'<dokumente doknr="BJNR1" builddate="{build}"><norm doknr="x" '
            f'builddate="{build}"><metadaten><jurabk>{law}</jurabk><standangabe>'
            '<standkommentar>Stand</standkommentar></standangabe></metadaten></norm>'
            '<norm doknr="y"><metadaten><enbez>§ 4</enbez><titel>Titel</titel>'
            '</metadaten><textdaten><text><Content><P>(1) <SUP class="Rec">1</SUP>10 m<SUP>2</SUP>:<DL><DT>1.</DT><DD>'
            '<LA>Eins.</LA></DD></DL>Danach.</P></Content></text><fussnoten><Content>'
            '<P>Zur Anwendung vgl. § 52</P></Content></fussnoten></textdaten></norm>'
            '</dokumente>'))
        target.writestr("bild.jpg", b"x")
    return stream.getvalue()


class LawTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def get(self, source, day=DAY, law="TestG", section="19"):
        return get(self.root, law, section, day, source)

    def files(self):
        return sorted(p.parent.name for p in self.root.glob("law/*/*/*.json"))

    def test_sentence_numbers_run_through_lists(self):
        result = self.get(Source())
        self.assertEqual(result["provision"]["text_de"],
                         "(1) [Satz 1] Fiktiv, wenn\n1. Eintrag.\n[Satz 2] Danach.")
        self.assertEqual(result["warnings"], [])

    def test_versions_are_kept_side_by_side(self):
        self.get(Source())
        self.get(Source(start="2025-03-01", text="Neu, wenn"))
        self.assertEqual(self.files(), ["neuris-2025-01-01-1-2025-02-01",
                                        "neuris-2025-03-01-1-2025-02-01"])

    def test_changed_text_within_a_version_is_an_error(self):
        self.get(Source())
        with self.assertRaisesRegex(ValueError, "differs"):
            self.get(Source(text="Anders, wenn"))

    def test_version_is_not_backdated(self):
        warnings = self.get(Source(), date(2024, 12, 31))["warnings"]
        self.assertIn("Do not use it for that day", warnings[0])

    def test_pending_amendments(self):
        for start, expected in [("1.6.2025", 1), ("2.6.2025", 0), ("unbekannt", 1)]:
            with self.subTest(start=start):
                source = Source(notices=[PENDING.format(start)])
                self.assertEqual(len(self.get(source)["warnings"]), expected)

    def test_offline_copy_is_labelled(self):
        with self.assertRaises(Unavailable):
            self.get(offline)
        self.get(Source())
        check = self.get(offline)["check"]
        self.assertEqual(check["status"], "not checked, stored copy")

    def test_similar_abbreviation_and_missing_section(self):
        with self.assertRaises(Unavailable):
            self.get(Source(law="TestGDV"))
        with self.assertRaisesRegex(ValueError, "missing"):
            self.get(Source(), section="19a")
        for law, section in [("../x", "19"), ("TestG", "../19")]:
            with self.assertRaises(ValueError):
                self.get(Source(), law=law, section=section)

    def test_gii_fallback(self):
        source = Source(gii=gii_archive())
        result = self.get(source, law="EStG", section="4")
        self.assertEqual(result["provision"]["text_de"],
                         "(1) [Satz 1] 10 m^2:\n1. Eins.\nDanach.")
        self.assertIn("§ 52", result["provision"]["footnotes"])
        self.assertIn("no start date", result["warnings"][0])
        source.gii = gii_archive(build="20250202")
        self.get(source, law="EStG", section="4")
        self.assertEqual(len(self.files()), 1)
        with self.assertRaisesRegex(ValueError, "not AO"):
            from_gii("AO", "4", source.gii)

    def test_translation_goes_stale(self):
        self.get(Source())
        read = lambda **k: translation(self.root, "TestG", "19", "ru", **k)["status"]
        self.assertEqual(read(), "missing")
        self.assertEqual(read(
            save="(1) [Satz 1] Вымышлено, если\n1. Пункт.\n[Satz 2] Затем."), "matches the stored text")
        self.get(Source(start="2025-03-01", text="Neu, wenn"))
        self.assertEqual(read(), "stale")

    def test_lossy_translation_is_refused(self):
        german = "(1) [Satz 1] Bis 25 000 Euro nach § 6a.\n1. Eins"
        self.assertEqual(compare(german, "(1) [Satz 1] До 25.000 евро по § 6a.\n1. Один"), [])
        for bad in ("(1) [Satz 1] До 20 000 евро по § 6a.\n1. Один",
                    "(1) [Satz 1] До 25 000 евро по § 6.\n1. Один",
                    "(1) До 25 000 евро по § 6a.\n1. Один",
                    "(1) [Satz 1] До 25 000 евро по § 6a. Один"):
            with self.subTest(bad=bad):
                self.assertTrue(compare(german, bad))

    def test_glossary_terms(self):
        path = self.root / "glossary/terms.json"
        path.parent.mkdir()
        path.write_text(json.dumps({"terms": [
            {"de": "Testwort", "forms": ["Testwort"]},
            {"de": "Anderes", "forms": ["Anderes"]}]}), "utf-8")
        result = self.get(Source(text="Testworte, wenn"))
        self.assertEqual([t["de"] for t in result["terms"]], ["Testwort"])
        text = "(1) [Satz 1] {}, если\n1. Пункт.\n[Satz 2] Затем."
        with self.assertRaisesRegex(ValueError, "Testwort"):
            translation(self.root, "TestG", "19", "ru", text.format("Слово"))
        translation(self.root, "TestG", "19", "ru", text.format("Testwort"))

    def test_glossary_file(self):
        path = Path(__file__).parent.parent / "glossary/terms.json"
        terms = json.loads(path.read_text("utf-8"))["terms"]
        self.assertEqual(len({t["de"] for t in terms}), len(terms))
        for term in terms:
            self.assertTrue(term["forms"] and term["source"] and term["explain_ru"])

    def test_import_keeps_the_age_of_the_archive(self):
        archive = self.root / "a.zip"
        archive.write_bytes(gii_archive())
        os.utime(archive, (1735732800, 1735732800))
        out = io.StringIO()
        with redirect_stdout(out):
            main(["--root", str(self.root), "import-gii", "EStG", str(archive), "4"])
        record, = json.loads(out.getvalue())["provisions"]
        self.assertEqual(record["retrieved_at"], "2025-01-01T12:00:00Z")
        # Without a connection the imported copy answers.
        self.assertEqual(self.get(offline, law="EStG", section="4")["provision"], record)

    def test_cases(self):
        hit = {"documentNumber": "A1", "courtName": "BFH", "documentType": "Urteil",
               "decisionDate": "2020-01-01", "fileNumbers": ["I R 1/20"],
               "ecli": None, "titleLine": "T"}
        page = {"totalItems": 1, "member": [
            {"item": hit, "textMatches": [{"text": "ein <mark>Wort</mark>"}]}]}

        def fetcher(url, conditions, limit=None):
            self.url = url
            return 200, {}, json.dumps(page if "?" in url else {
                "leitsatz": "L", "gruende": "G"}).encode()

        found = cases("Wort & mehr", "BFH", fetcher=fetcher)
        self.assertIn("searchTerm=Wort+%26+mehr", self.url)
        self.assertEqual(found["decisions"][0]["matches"], ["ein Wort"])
        self.assertNotIn("gruende", case(self.root, "A1", fetcher=fetcher))
        self.assertEqual(case(self.root, "A1", True, fetcher)["gruende"], "G")
        self.assertFalse((self.root / "law").exists())
        with self.assertRaises(ValueError):
            case(self.root, "../x", fetcher=fetcher)


if __name__ == "__main__":
    unittest.main()
