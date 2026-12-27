# LEGALGRAPH-DE

[Русский](README.ru.md)

**A model-independent, source-grounded legal information toolkit for Germany.**

LEGALGRAPH-DE is intended to make official German legal information easier to navigate, verify, and understand for humans and AI agents. It is not a law firm, tax advisory service, or autonomous filing agent. The project provides information infrastructure: source metadata, a versioned citation graph, multilingual terminology and translation notes, and reproducible research workflows.

## Status

Early development. An agent can look up current federal provisions and federal court decisions in official sources and save provisions and draft translations here; see [tools](tools/README.md). The citation graph and the [overview of stored provisions](law/INDEX.md) grow with use. There is no validated legal corpus, verified version history, search service, or filing integration yet. Do not rely on this repository for an individual legal or tax decision.

## Approach

- The German original published by the relevant authority is the reference; consolidated texts, authentic publications, court decisions and administrative guidance have distinct legal roles.
- Maintain a compact index and graph; retrieve and cache only the documents required for research. Preserve the exact source revision used.
- Keep original XML/PDF intact; generate normalized search records and Markdown views. Do not maintain a second independent copy of the law in Markdown.
- Align unofficial German/Russian/English terminology and translations to the original version. Mark unreviewed translations and version changes explicitly.
- Expose bounded, read-oriented tools to agents. An agent must retrieve evidence and identify missing facts before drawing a conclusion.

## Repository map

| Path | Purpose |
|---|---|
| [AGENTS.md](AGENTS.md) | Mandatory repository and research rules for agents |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Data flow, versions, graph and design decisions |
| [docs/DATA_POLICY.md](docs/DATA_POLICY.md) | Provenance, safety, privacy and publication boundary |
| [sources/](sources/README.md) | Curated source registry and retrieval policies |
| [schemas/](schemas/README.md) | Draft record contracts and JSON Schemas |
| [law/](law/README.md) | Curated metadata and research index, no bulk mirrors |
| [graph/](graph/README.md) | Traceable typed relations between records |
| [glossary/](glossary/README.md) | Trilingual terminology and citation notation |
| [translations/](translations/README.md) | Version-aligned, unofficial translation workflow |
| [workflows/](workflows/README.md) | Reusable informational procedure descriptions |
| [skills/](skills/README.md) | Draft reusable agent research skills |
| [tools/](tools/README.md) | Local UStG snapshot tools and proposed CLI/MCP |
| [tests/](tests/README.md) | Unit tests, proposed acceptance tests and synthetic research cases |
| [LICENSES/](LICENSES/README.md) | Source-specific rights and licensing decisions |

## Initial scope

German federal tax and administrative information for independent business research: AO, EStG/EStDV, UStG/UStDV, selected GewStG, HGB and applicable BMF/ELSTER materials. These are source priorities, not claims about any individual's tax obligations. Later domains can be added as independent sources/profiles.

## Use and legal boundaries

Always inspect the cited German source and applicable period. Unknown facts, unresolved source conflicts, or unavailable historical versions must be reported, not guessed. Users remain responsible for their decisions. This project makes no guarantee of completeness, accuracy or legal validity of generated answers. Personal documents and real tax data do not belong in the repository.

Original code is licensed under [Apache-2.0](LICENSE), and original documentation under [CC BY 4.0](LICENSES/CC-BY-4.0.txt). Source materials retain their own legal status and terms. See [licensing notes](LICENSES/README.md).
