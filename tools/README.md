# Tooling

## Legal lookup (experimental)

Run from the repository root with Python 3.11+. No packages are needed.

| Command | Result |
|---|---|
| `python3 -m tools.law get UStG 19 --date 2026-05-01` | German text, source, version and warnings. Saves the provision under `law/` |
| `python3 -m tools.law cases "Kleinunternehmer" --court BFH` | Search in federal court decisions |
| `python3 -m tools.law case STRE201310305 --full` | One decision; not saved in Git |
| `python3 -m tools.law translation UStG 19 ru --save FILE` | Reads or saves a translation bound to the German text |
| `python3 -m tools.law refresh` | Checks all stored provisions again and reports new versions and notices |
| `python3 -m tools.graph related UStG 19` | Provisions cited there, stored provisions that cite it, linked decisions |
| `python3 -m tools.graph search "Kleinunternehmer"` | Searches stored texts and translations, also by part of a word |
| `python3 -m tools.graph link-case STRE201310305 UStG 19` | Links a decision you read to a stored provision |
| `python3 -m tools.graph rebuild --check` | Checks that the graph and `law/INDEX.md` match the stored provisions |
| `python3 -m tools.law import-gii EStG ARCHIVE 4 11` | Saves sections from a GII archive you downloaded |

`get` asks [NeuRIS](https://docs.rechtsinformationen.bund.de/) first, then Gesetze im Internet. NeuRIS is a trial service. On 2026-12-27 it held UStG, UStDV and EStDV, but not EStG, AO, GewStG or HGB, and no BMF letters. Both sources offer only the current text, so an earlier date gives a warning instead of a historical version. On that day the text of all 88 UStG sections was the same in both sources, apart from whitespace.

The commands exit with 3 when no source could be reached and no stored copy exists.

Two GitHub workflows use these tools. `check.yml` runs the tests and the graph check on every push. `refresh.yml` runs `refresh` every Monday or on demand and proposes changes on the branch `auto/refresh-laws`. It opens a pull request if the repository allows Actions to do so, otherwise an issue. On 2026-12-27 GitHub's servers reached NeuRIS but not Gesetze im Internet, so provisions from there (EStG, AO, GewStG, HGB) are reported as not checked. The agent has to check them when it uses them. GitHub disables the schedule after 60 days without repository activity.

## UStG archive snapshots (experimental)

Run from the repository root with Python 3.11+. No packages are needed.

| Command | Result |
|---|---|
| `python3 -m tools.gii_sync sync` | Makes one conditional request for the GII UStG archive, stores accepted bytes unchanged in `.cache/raw/de.gii/<sha256>` and appends the attempt to `.data/manifests/de.gii/ustg_1980.jsonl` |
| `python3 -m tools.gii_sync read 19` | Offline version and anchor records for one section of the last accepted snapshot, with the time and outcome of the last check |
| `python3 -m tools.gii_ustg ARCHIVE 19 --sha256 DIGEST --observed-at TIME` | The same section from an archive you pin yourself |

`sync` exits with 0 for `new`, `changed` and `unchanged`. It exits with 3 for `unavailable`, `rate-limited`, `missing` and `rejected` (an unexpected response or archive). It does not retry or follow redirects. `changed` means different archive bytes, not a change in the law. Every version record has status `unknown`, because a snapshot does not establish validity.

`tools/version_lookup.py` selects a dated anchor from coverage that was reviewed beforehand. It is not connected to the snapshots yet.

The sync has been tested with synthetic archives and a local server only. The archive reader was checked against the live archive on 2026-12-27, but `sync` itself could not reach the site from the cloud environment.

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
