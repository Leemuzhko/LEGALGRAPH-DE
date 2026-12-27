"""Select a unique anchor from pre-reviewed, inclusive coverage intervals.

The caller supplies evidence already reviewed for the requested purpose.
A snapshot observation or a publication date alone grants no coverage.
"""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Coverage:
    work: str
    section: str
    version: str
    first: date
    last: date
    evidence: str


def lookup(rows, work, section, as_of, *, dependencies=()):
    """Return no anchors if any required version is missing or ambiguous."""
    rows = tuple(rows)
    selected = {}
    for key in (section, *dependencies):
        matches = [
            row for row in rows
            if row.work == work and row.section == key
            and row.first <= as_of <= row.last
        ]
        if len(matches) != 1 or not matches[0].evidence or not matches[0].version:
            return {"status": "version unverified", "section": key}
        selected[key] = matches[0]
    return {"status": "matched", "anchors": selected}
