"""Synthetic provisions only."""

import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from tools.graph import citations, link_case, rebuild, related, search, update
from tools.law import _store, refresh, stored, translation
from tests.test_law import PENDING, Source, offline


def targets(text, law="UStG"):
    return [(c["act"] or c["unresolved"], c["section"], c["detail"], c["basis"])
            for c in citations(law, text)]


class CitationTest(unittest.TestCase):
    def test_targets(self):
        for text, expected in [
            ("nach § 4 Nummer 8 Buchstabe a bis h, Nummer 9 Buchstabe a und im",
             [("UStG", "4", "Nummer 8 Buchstabe a bis h, Nummer 9 Buchstabe a", "implied")]),
            ("§ 149 Absatz 1 Satz 2 der Abgabenordnung und § 18 Absatz 4a dieses Gesetzes",
             [("AO", "149", "Absatz 1 Satz 2", "explicit"),
              ("UStG", "18", "Absatz 4a", "explicit")]),
            ("nach § 1 Abs. 1 Nr. 1 EStG", [("EStG", "1", "Abs. 1 Nr. 1", "explicit")]),
            ("§ 75 des Fünften Buches Sozialgesetzbuch", [("SGB V", "75", None, "explicit")]),
            ("§ 7 des Beispielgesetzes", [("Beispielgesetz", "7", None, "explicit")]),
            ("§ 5 Satz 1 erster Halbsatz des Einkommensteuergesetzes",
             [("EStG", "5", "Satz 1 erster Halbsatz", "explicit")]),
            ("§ 3 der Unternehmer", [("UStG", "3", None, "implied")]),
            ("Artikel 288 der Richtlinie 2006/112/EG",
             [("Richtlinie 2006/112/EG", "Art. 288", None, "explicit")]),
        ]:
            with self.subTest(text=text):
                self.assertEqual(targets(text), expected)

    def test_lists_and_ranges(self):
        found = citations("UStG", "die §§ 4, 5a und 7 bis 9 der Abgabenordnung")
        self.assertEqual([(c["act"], c["section"], c["range"]) for c in found],
                         [("AO", "4", False), ("AO", "5a", False),
                          ("AO", "7", True), ("AO", "9", True)])

    def test_unclear_act_is_not_guessed(self):
        for text in ("§ 72 und § 93 der Abgabenordnung",
                     "§ 72 in Verbindung mit § 93 der Abgabenordnung",
                     "die §§ 72 und der Zweite Teil der Abgabenordnung"):
            with self.subTest(text=text):
                self.assertEqual(targets(text)[0][3], "ambiguous")

    def test_enabling_act(self):
        self.assertEqual(targets("§ 14 des Gesetzes", "UStDV")[0][0], "UStG")
        self.assertEqual(targets("§ 14 des Gesetzes")[0][0], "Gesetz")


class GraphTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def store(self, law, section, text, version="v1", day="2025-01-01"):
        return _store(self.root, law, section, {
            "version": version, "version_date": None, "heading": f"Titel {section}",
            "text_de": text, "footnotes": "", "source_url": "https://example.invalid",
            "unhandled_tags": []}, [], day + "T00:00:00Z")

    def test_related(self):
        self.store("UStG", "19", "(1) [Satz 1] A. [Satz 2] Nach § 20 und § 19 Absatz 2.\n"
                                 "(2) [Satz 1] § 7 des Beispielgesetzes.")
        self.store("UStG", "20", "(1) Siehe § 19.")
        result = related(self.root, "UStG", "19")
        self.assertEqual(result["cites"], [{"to": "UStG § 20", "stored": True, "places": [
            {"at": "Abs. 1 Satz 2", "quote": "§ 20", "basis": "implied"}]}])
        self.assertEqual(result["unresolved"][0]["at"], "Abs. 2 Satz 1")
        self.assertEqual(result["cited_by_stored"][0]["from"], "UStG § 20")

    def test_derived_files_can_be_rebuilt(self):
        self.store("UStG", "19", "Nach § 20.")
        self.assertEqual(rebuild(self.root, check=True), [])
        path = self.root / "graph/UStG/v1/19.jsonl"
        path.write_text("", "utf-8")
        self.assertEqual(rebuild(self.root, check=True), [str(path)])
        rebuild(self.root)
        self.assertEqual(json.loads(path.read_text("utf-8"))["to"], "UStG § 20")

    @unittest.skipIf(sqlite3.sqlite_version_info < (3, 34), "no trigram tokenizer")
    def test_search(self):
        self.store("UStG", "19", "Besteuerung der Kleinunternehmer")
        self.store("UStG", "20", "Etwas anderes")
        translation(self.root, "UStG", "19", "ru", "Малые предприниматели")
        for query, language in [("unternehmer", "de"), ("предпринимател", "ru"),
                                ("Kleinunternehmer fehlt", "de"), ('"; DROP', None)]:
            with self.subTest(query=query):
                hits = search(self.root, query)["hits"]
                self.assertEqual([(h["provision"], h["language"]) for h in hits],
                                 [("UStG § 19", language)] if language else [])

    def test_case_link_holds_no_decision_text(self):
        self.store("UStG", "19", "Text")
        decision = {"id": "A1", "gericht": "BFH", "datum": "2020-01-01", "ecli": None,
                    "aktenzeichenListe": ["I R 1/20"], "url": "https://example.invalid",
                    "leitsatz": "Geheim"}
        link_case(self.root, decision, "UStG", "19")
        saved = (self.root / "graph/cases/A1.json").read_text("utf-8")
        self.assertNotIn("Geheim", saved)
        self.assertEqual(related(self.root, "UStG", "19")["decisions"][0]["id"], "A1")
        self.assertIn("I R 1/20", (self.root / "law/INDEX.md").read_text("utf-8"))
        self.assertEqual(rebuild(self.root, check=True), [])
        with self.assertRaises(ValueError):
            link_case(self.root, decision, "UStG", "1")

    def test_refresh(self):
        from tools.law import get
        get(self.root, "TestG", "19", fetcher=Source())
        status = self.root / "law/TestG/status.json"
        old = status.read_text("utf-8").replace("checked_on\": \"2", "checked_on\": \"1")
        status.write_text(old, "utf-8")
        self.assertEqual(refresh(self.root, Source()),
                         {"checked": 1, "changed": [], "unavailable": [], "failed": []})
        self.assertEqual(status.read_text("utf-8"), old)
        self.assertEqual(len(refresh(self.root, offline)["unavailable"]), 1)
        self.assertEqual(status.read_text("utf-8"), old)
        notice = Source(notices=[PENDING.format("1.1.2030")])
        self.assertIn("notices", refresh(self.root, notice)["changed"][0])
        newer = Source(start="2025-03-01", text="Neu, wenn",
                       notices=[PENDING.format("1.1.2030")])
        self.assertIn("new text", refresh(self.root, newer)["changed"][0])

    def test_section_not_yet_seen_in_new_version(self):
        self.store("UStG", "19", "Alt")
        self.store("UStG", "20", "Neu", "v2", "2025-02-01")
        record, status = stored(self.root, "UStG", "19")
        self.assertEqual((record["version"], status["version"]), ("v1", "v2"))


if __name__ == "__main__":
    unittest.main()
