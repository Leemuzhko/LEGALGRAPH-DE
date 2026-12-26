# Source registry

[registry.json](registry.json) is the initial source inventory, not a local corpus and not a claim that the adapters are working. Each entry describes an official publication, a consolidated source, guidance/form service, or a separately labelled discovery source.

Before enabling an adapter, inspect the current documentation, coverage, identifier scheme, publication/validity metadata, relevant terms and access limits. Record explicit permission/rights decisions separately. Prefer official machine-readable interfaces over scraping. Do not query public endpoints with private case identifiers.

New source checklist:
- stable source ID, issuer, jurisdiction and document types;
- direct URLs/documentation, source role, available formats and known coverage;
- retrieval and version policy, rate limits, credentials held locally if necessary;
- rights and redistribution restrictions; default to local cache until resolved;
- fixtures without personal data, expected errors and date of live verification.

On 2026-12-26 the linked documentation was reviewed for the initial proposal. No live API contract or data completeness has been established by this scaffold.
