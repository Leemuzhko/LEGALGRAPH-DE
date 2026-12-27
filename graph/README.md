# Citation and legal relationship graph

## What exists

The graph grows with use. Whenever `tools.law` stores a provision, `tools.graph` writes its citations to `graph/<act>/<version>/<section>.jsonl`, one per line, with the Absatz, sentence, quote and text digest. `python3 -m tools.graph rebuild` recreates these files from `law/`.

- `basis` is `explicit` when the text names the act, `implied` when it names none and the same act is assumed, and `ambiguous` when a later name may also apply. Ambiguous and unknown acts stay in `unresolved_target`.
- For a range such as §§ 7 to 9 only both ends are stored, with `range` set.
- `graph/cases/<id>.json` links a decision that was read to a provision. It holds metadata, not the text, and is not derived from `law/`.
- All edges are `unverified`. References such as "Absatz 2" or "Satz 1" without a § are not extracted.

Search needs no stored database: `python3 -m tools.graph search` builds an SQLite FTS5 index in memory each time.

## Design

Use typed, provenance-backed edges, not just Markdown hyperlinks or similarity scores. Start with exact structural containment and source citations. Extend semantics only with explicit evidence and review.

| Type | Meaning |
|---|---|
| contains | Work/version to structural anchor |
| cites | Source explicitly cites a law, provision or decision |
| amends / repeals | Document or provision explicitly changes another |
| supersedes | An identified later version replaces a prior one within specified scope |
| defines | A provision defines a term for a documented context |
| exception_to / subject_to | Explicit exception or condition with source span; review mandatory |
| interprets | Decision or authority addresses a specific norm; no assumption of binding scope |
| guides_application_of | Administrative guidance identifies a covered norm/topic |
| implements / transposes | Documented relation between EU and national legal measures |
| form_requires | Official form/version and instruction reference a requirement |
| translation_of | Version-aligned translation/segment link |

Every edge records source version and passage/span; observed vs inferred vs reviewed status; date, direction, context and method. Cite/extract is not equivalent to legal applicability. Do not label every related case as precedent; do not infer exception, repeal or hierarchy purely from embeddings. Missing graph relations do not prove absence.

If importing [Open Legal Data's graph](https://huggingface.co/datasets/openlegaldata/legal-citation-graph-germany), keep it as a clearly attributed, separately licensed discovery dataset; reconcile identifiers to official versions and review ODbL/other rights before publication. Do not conflate duplicate edges or aggregate data with independently verified legal coverage.
