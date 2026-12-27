"""Synthetic coverage only. Run python3 -m unittest discover -s tests -v."""

from dataclasses import replace
from datetime import date
import unittest

from tools.version_lookup import Coverage, lookup


BEFORE = date(2024, 12, 31)
AFTER = date(2025, 1, 1)
WORK = "example:UStG"
OLD = Coverage(WORK, "19", "example:a", BEFORE, BEFORE, "fixture:a")
NEW = Coverage(WORK, "19", "example:b", AFTER, AFTER, "fixture:b")
TRANSITION = Coverage(WORK, "27", "example:c", BEFORE, AFTER, "fixture:c")


def query(day, *rows):
    return lookup(rows, WORK, "19", day, dependencies=("27",))


class VersionLookup(unittest.TestCase):
    def test_boundary_and_exact_section(self):
        for day, expected in [(BEFORE, OLD), (AFTER, NEW)]:
            with self.subTest(day=day):
                result = query(day, NEW, replace(NEW, section="19a"), OLD, TRANSITION)
                self.assertEqual(result["anchors"], {"19": expected, "27": TRANSITION})

    def test_no_latest_fallback(self):
        self.assertEqual(query(BEFORE, NEW, TRANSITION),
                         {"status": "version unverified", "section": "19"})

    def test_transition_coverage_must_include_requested_day(self):
        self.assertEqual(query(AFTER, NEW, replace(TRANSITION, last=BEFORE)),
                         {"status": "version unverified", "section": "27"})

    def test_ambiguous_or_unsupported(self):
        for rows in [(NEW, replace(NEW, version="example:d")),
                     (replace(NEW, evidence=""),),
                     (replace(NEW, work="example:other"),)]:
            with self.subTest(rows=rows):
                self.assertEqual(query(AFTER, TRANSITION, *rows),
                                 {"status": "version unverified", "section": "19"})
