# Draft data contracts (0.1)

The first draft JSON Schemas cover [snapshot observations](snapshot.schema.json), [versions](version.schema.json) and [anchors](anchor.schema.json), as produced by `tools.gii_sync`. They are not frozen and may change incompatibly. The other records below are design contracts only. Freeze and validate the first JSON Schema only after actual representative official XML/PDF inputs have been mapped. Store dates ISO 8601; explicit null/unknown rather than guessed values; distinguish a stable identity from its version.

## Source and snapshot

| Record | Required fields / semantics |
|---|---|
| Source | source_id, issuer, jurisdiction, role, documentation_url, scope, access/rights policy, adapter/review status |
| Raw snapshot | snapshot_id, source_id, retrieved_url, media_type, observed_at, hash_algorithm + digest, raw_ref, retrieval_status, source metadata, access evidence |
| Work | work_id, document_type (law, regulation, decision, official guidance, form, publication, legislative proposal, secondary), jurisdiction, issuer, external identifiers/aliases, title_de |
| Version | version_id, work_id, snapshot_id, published_on, valid_from/to (legal validity), applicable_from/to or tax periods (where documented), status (current/historical/future/unknown), version_evidence_refs, uncertainty |
| Anchor | anchor_id, version_id, stable section path/ID, original German text or source span, parent_anchor_id, source selector, normalization revision and status |
| Translation | translation_id, anchor_id, source_version_id + digest, language, translated_text, terminology references, method/reviewer, translated_at, status (draft/reviewed/stale/rejected), notes |
| Edge | edge_id, from_id, to_id or unresolved_target, relation_type, evidence anchor/span, extracted_by, extracted_at, confidence_status (unverified/verified/disputed/stale), review notes |
| Evidence bundle | query category, jurisdiction, requested_as_of/tax_period, retrieved anchor IDs, source versions/URLs/hashes, access/freshness status, unresolved dependencies, retrieval trace (no private facts) |

A version's textual hash does not establish when it took legal effect. A version can be observed at multiple times. An anchor's stable conceptual path (e.g. law + § + Abs. + Satz) is distinct from the version-specific anchor ID. Do not derive stable identity from text alone, nor guess citations when parsing fails.

## Example (synthetic only; NOT a real law)

```json
{
  "work_id": "example:fictional-act",
  "version_id": "example:fictional-act:v1",
  "source_id": "example:synthetic",
  "anchor_id": "example:fictional-act:v1:section-1",
  "source_url": null,
  "jurisdiction": "TEST",
  "document_type": "fixture",
  "published_on": "2020-01-01",
  "valid_from": "2020-01-01",
  "valid_to": null,
  "applicable_period": null,
  "version_status": "fixture",
  "source_hash": null,
  "review_status": "synthetic",
  "text_de": "Fiktiver Testtext. Keine Rechtsnorm."
}
```

Production records require actual origin, original digest and verifiable anchor. The synthetic namespace cannot enter production evidence bundles. Unresolved target references must remain unresolved rather than be mapped to a similar-looking section. Machine-generated relations/translation labels remain explicitly unreviewed until tested and approved.
