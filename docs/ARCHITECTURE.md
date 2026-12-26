# Architecture (design draft)

## Architecture decision: hybrid, local-first

Do not mirror all German legislation and millions of court decisions in Git. The repository is a versioned knowledge/navigation layer and tool code, not the authoritative legal text source. The local runtime downloads narrowly scoped public originals as needed, retains used revisions, and derives machine-friendly representations and indexes.

```text
Official sources + explicitly identified discovery sources
      | source adapter (read-only, conditional fetch, manifest)
      v
Immutable local source snapshots (XML/PDF/HTML + metadata/hash)
      | parse, validate, normalize (never overwrite raw)
      v
Legal works, versions, structural anchors, typed evidence edges
      | indexed lexical search / bounded traversal / optional semantic rank
      v
Local CLI or MCP -> compact evidence bundle (Markdown/JSON)
      |
      +-> trilingual glossary/translation views
      +-> agent research method -> evidence-linked draft conclusions
```

Git contains source registry, configuration, schemas, selected curated metadata/edges, original project documentation, tests, and permission-cleared translation material. Cache, indexes, embeddings, raw downloads and user workspaces are local artifacts, not committed. A small public permitted fixture may be accepted in a separate reviewed PR with provenance, not a whole database dump.

## Identity and time

- Stable external identities: ELI for legislation where provided; ECLI and issuing court/file number for decisions; official publication reference, issuing body, identifier and date for guidance/forms. Preserve external URI and aliases; a redirect or display heading is not a stable version ID.
- Work identity (law/paragraph/case as a conceptual object) is distinct from version identity. A version can contain structured child anchors such as section, paragraph, sentence, list item. Legal identifiers and anchor paths must not be reconstructed from uncertain OCR.
- Keep publication date, legal entry into force, cessation, relevant application/tax period, and retrieval/observation time as distinct axes. Use unknown values explicitly. A date printed on the document may not establish the period to which a provision applies. Track transitional provisions, retroactive amendments and pending/future versions separately.
- A content digest detects changes, not authenticity. Preserve origin, retrieval outcome, media type, exact raw bytes and parser version. Source revisions remain immutable; normalized corrections are separate processing revisions linked to the same original hash.

## Retrieval and updates

1. Import an authoritative catalog/TOC and store a compact index. Prioritize a small federal tax collection (AO, EStG/EStDV, UStG/UStDV, relevant GewStG/HGB) where complete XML of individual acts is practical and permitted; on-demand for other texts, court cases and guidance.
2. Resolve a query to identifiers with local FTS and aliases, then use official adapters and discovery sources. Parse full structured act when appropriate, return the relevant passage and narrow dependency closure.
3. Revalidate required sources before material conclusions; use conditional HTTP requests when supported. Distinguish checked-no-change, changed, offline, rate-limited, missing, and unknown. Never report stale data as current.
4. On change, keep both original snapshots, create a diff by legal anchor, invalidate dependent translations, edge assessments, hand-curated rules and affected tests. Do not silently rewrite old answers. A human-reviewable change report lists additions, deletions, changed anchors, source rights and uncertain applicability.
5. For historical questions, use a verified historical version or actual amendment/publication and transition material. Never backdate the currently downloaded consolidated text. The publication record and consolidated version are distinct documents.
6. Implement local manual sync first; optional incremental schedule only when retention, source conditions and test results are understood.

Source priorities are configurable. The official consolidated law service is an efficient default, but authoritative legal effect is assessed from publication, relevant legal provisions and case context. Official NeuRIS is in development; no assumption of complete coverage or stable endpoint contract. See registry.

## Storage and search (proposed)

Start simple: SQLite with FTS5, document/version/anchor/edge/translation tables, deterministic relational joins or bounded recursive traversal. Use portable records (JSON/JSONL) and a version manifest for import/export where rights allow. Add vector search only after measured retrieval benefit. Ranking and semantic extraction may suggest candidates but cannot prove legal conclusions. Search should return compact citations + excerpt + provenance, not entire laws to the model. Separate deterministic exact citation resolution from semantic search. Record provenance for both nodes and relations.

Example paths from repository root: `sources/registry.json` (curated, committed); `.cache/raw/<source>/<hash>` (ignored); `.data/index.sqlite` (ignored); `.data/manifests/` (ignored); `reports/local/` (ignored). Private user data lives in a separate secured workspace outside the public checkout. Cache paths are illustrative, not an implemented interface.

## Verification levels

- **Structural:** record parses; exact source identity/hash/anchor exists.
- **Temporal:** claimed applicability supported by source for the requested period; unknown/contested is not pass.
- **Semantic:** retrieved passage supports the claim; distinctions and exceptions reviewed. Automated semantic judgments are fallible.
- **Case-specific:** user facts and legal interpretation evaluated; uncertain or consequential matters may need a qualified adviser. No claim that this toolkit validates individual returns.

## Extensibility

Jurisdiction/source profiles separate German federal law, EU law, Länder, municipalities and treaty material. Keep source hierarchy explicit, avoid imposing one ranking on all contexts (EU primacy and the effect of decisions/guidance depend on the question). The core schema does not contain tax-specific logic. A tax profile may add curated procedures, official form-version mappings and test cases. The initial design does not implement calculations or filing.

## Suggested first milestones

1. A small source registry and manual catalog import; XML parser + deterministic anchor IDs; resolve one federal provision, return exact German text.
2. Versioned cache + source hash and change report; historical and future version tests. Lexical index and typed citation edges, including unresolved targets.
3. Trilingual citation notation and glossary; two small permission-cleared translations with segment alignment and review tags.
4. Read-only CLI, then equivalent MCP; run agent research on fixed synthetic case questions. Compare citation accuracy, coverage, abstention, latency and budget against ordinary search and existing MCPs.
5. Add tax procedure descriptions, rules/exception links, and additional sources only when justified by real queries. Keep private workspaces and public data strictly separate.

Nothing here is an implementation claim. No hosting or LLM integration is necessary for phases 1–3.
