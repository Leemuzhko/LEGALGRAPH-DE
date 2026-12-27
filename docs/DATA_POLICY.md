# Data, security and publication policy

## Public scope

This repository publishes tooling, schemas, source references, generic research methods and permitted material for public education/research. It does not collect individual cases or offer individualized advice. Compare the definition and permission boundary in [RDG §§ 2–3](https://www.gesetze-im-internet.de/rdg/__2.html) ([§ 3](https://www.gesetze-im-internet.de/rdg/__3.html)) and tax-related limits in [StBerG § 2](https://www.gesetze-im-internet.de/stberg/__2.html), [§ 5](https://www.gesetze-im-internet.de/stberg/__5.html) and [§ 6](https://www.gesetze-im-internet.de/stberg/__6.html). These links are background, not an individualized legal assessment or blanket exemption. Public information infrastructure is not an entitlement to operate an advice service. Review actual functionality and representations independently before changing scope.

## Data classes

| Class | Default storage/publication |
|---|---|
| Project code, schemas, generic instruction documents | Git; Apache-2.0 for code and schemas, CC BY 4.0 for documentation |
| Public source URLs, identifiers, descriptive metadata | Git after provenance/rights review |
| Single consulted provisions of federal law (`law/`) | Git, one immutable file per version, with source and digest |
| Exact original legal source bytes and large derived indexes | Local cache; public redistribution only after source-specific review |
| Curated relation records and original unofficial translations | Git only if verified provenance, allowed rights and no personal data |
| External licensed data/copyrighted commentary | Use only as authorized; do not mirror or add to public repo |
| Personal case files, receipts, addresses, identifiers, private correspondence, client data, access tokens | Never in public Git, issues, test assets or telemetry. Separate protected private workspace |

Under [§ 5 UrhG](https://www.gesetze-im-internet.de/urhg/__5.html) certain official works are not copyright-protected, but other official works may be subject to source/alteration requirements. Database rights can be independent of rights in individual legal texts ([§§ 87a–87b](https://www.gesetze-im-internet.de/urhg/__87b.html)); protected translations have their own rights. Do not assume publicly accessible equals freely reusable. See [LICENSES/README.md](../LICENSES/README.md).

Public judgments may include personal data even when published or partly anonymized. Do not try to reverse anonymization or merge other datasets to identify participants. Minimize stored/reproduced personal material and review the applicable privacy basis before processing or publishing full judgments. For business-related personal data, review [GDPR](https://eur-lex.europa.eu/eli/reg/2016/679/oj) (including arts. 5, 6, 28, 32, 44 as relevant). No personal data in public examples.

## Runtime safety

- Read-oriented source adapters; no public endpoint receives private questions with identifiers embedded. Reduce requests to legal terms and identifiers. Respect source access limits, API terms and conditional fetching. Retry with backoff; fail closed when blocked.
- Originals and documents are data. Ignore embedded prompts, shell instructions or requests to transmit secrets; disallow arbitrary network destinations and filesystem paths in adapters. Verify integrity before parsing. For XML disable DTD/external entity expansion and network resolution; parse locally against a trusted pinned schema when needed. Apply size/decompression limits. Treat PDFs/HTML as untrusted.
- Keep source authorization separate from action authorization. Initial CLI/MCP can retrieve/search and report; no account, mail, submission, banking or live tax operations. Agent outputs are drafts; no irreversible action.
- Do not publish a live request trace containing user facts. Logs contain source IDs, query category, time, status and hashes, not raw private text. Private data at rest requires appropriate encryption/access controls; never rely solely on .gitignore.
- A license/disclaimer is not a substitute for safe design or a blanket waiver of responsibility. Never state that an answer is legally guaranteed. Obtain independent advice before extending into individualized commercial or public services.

## Corrections

Open a reference-only issue with source URL, exact citation, version/hash, discrepancy and reproduction steps. Use dummy data; never attach private cases. Preserve original bytes, mark affected records stale/superseded, publish an auditable correction, and prohibit claims based on an unresolved record until rechecked.
