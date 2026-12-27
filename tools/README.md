# Tooling

## Implemented (experimental, UStG only)

Run from the repository root with Python 3.11+. No packages are needed.

| Command | Result |
|---|---|
| `python3 -m tools.gii_sync sync` | Makes one conditional request for the GII UStG archive, stores accepted bytes unchanged in `.cache/raw/de.gii/<sha256>` and appends the attempt to `.data/manifests/de.gii/ustg_1980.jsonl` |
| `python3 -m tools.gii_sync read 19` | Offline version and anchor records for one section of the last accepted snapshot, with the time and outcome of the last check |
| `python3 -m tools.gii_ustg ARCHIVE 19 --sha256 DIGEST --observed-at TIME` | The same section from an archive you pin yourself |

`sync` exits with 0 for `new`, `changed` and `unchanged`. It exits with 3 for `unavailable`, `rate-limited`, `missing` and `rejected` (an unexpected response or archive). It does not retry or follow redirects. `changed` means different archive bytes, not a change in the law. Every version record has status `unknown`, because a snapshot does not establish validity.

`tools/version_lookup.py` selects a dated anchor from coverage that was reviewed beforehand. It is not connected to the snapshots yet.

The sync has been tested with synthetic archives and a local server only. A run against the live source is still outstanding.

## Proposed (not implemented)

Start with a local, deterministic CLI and share a typed read-only core for a Model Context Protocol adapter. The following command names are *proposed*, not runnable.

| Operation | Inputs / result |
|---|---|
| search | Jurisdiction, German/translated query, optional date/period and kind, bounded results with stable IDs and role |
| get-law / get-document | Work ID/external citation + as-of date, exact source revision and compact anchor excerpts or explicit unresolved status |
| get-related | Versioned node, relation filter, depth/budget, evidence-backed edges and unresolved references |
| check-version | Source/version ID, requested period; observed status, latest provenance and unresolved applicability |
| get-translation | Anchor/version/hash/language; matching unofficial translation or not-found/stale |
| get-procedure | Procedure ID, relevant period; generic workflow and source dependencies, not personalized advice |
| sync (beyond UStG) | Selected source IDs; bounded manual catalog/download update, new revision/change report |
| verify | Known local bundle; hashes, citations/anchors, graph integrity and translation freshness; no promise of legal correctness |

Implement normalized records and deterministic resolver before embeddings or multi-agent orchestration. Use local files, SQLite/FTS, explicit connection/timeout limits and caching. Return concise JSON or Markdown with original text and provenance, and explicit error states (unavailable, stale, coverage unknown, ambiguous, missing historical version). Exclude write/feedback features from the initial research MCP surface. Do not create a service, require a specific LLM or store prompts by default.

Compare with existing tools before building:
- [Open Legal Data API/MCP](https://de.openlegaldata.io/pages/api/), useful citation traversal/search, ODbL database; non-government source.
- [de-eli-mcp](https://github.com/matematicsolutions/de-eli-mcp), multi-source German-law MCP; audit project code, license and data contracts independently.
- [DigitalService NeuRIS](https://github.com/digitalservicebund/ris-search), official project (development stage).
 
Integrate or reuse only after rights/contract review; do not assume any third-party tool can verify legal applicability. No external connector installation, account creation, API key or open-ended download in this scaffold.
