# Unofficial multilingual translations

The project may create its own Russian and English translations of permission-cleared German source segments. The German original stays unchanged, and the translation is a learning aid, not authentic law. Even official-hosted [Gesetze im Internet translations](https://www.gesetze-im-internet.de/Teilliste_translations.html) have their own rights notice and do not have legal effect in place of the German text. Link them for reference when useful, do not copy them into the repository without permission.

## Workflow

1. Retrieve the exact German revision and record identifier, full citation, source URL, digest, official publication/reference and relevant period. Confirm redistribution/translation rights. Do not translate an ambiguous OCR or uncertain segment as if definitive.
2. Segment by source structure: §/Art., Absatz, Satz, Nummer, letter, headings, annex/table cell. Preserve the original numbers and anchors. Link translation to source anchor and hash.
3. Translate directly from German into RU/EN (not via one target language), using the versioned glossary. Respect negation, modality, conditions, conjunction/disjunction, defined terms, cross-references, monetary/time units, logical scope and exceptions. Preserve the German term when there is no clear equivalent.
4. Keep distinct fields/sections for translation, translator note and plain-language explanation. Explanations may be helpful but cannot be represented as text of the law. No legal recommendation in a translation.
5. Check alignment and completeness, number/reference parity, dates and amounts, and ambiguity; use a separate reviewer for consequential terminology. Automated back-translation can help catch discrepancies but is not legal review. Record method and status honestly: draft, structurally checked, linguistically reviewed, legally reviewed (only when actually qualified), stale, rejected.
6. On original or glossary change, mark affected entries stale. Do not treat a stale translation as current. Keep past revisions for audit, subject to lawful retention.
7. Do not include private cases or protected publisher translations. Mark all exported materials as unofficial and display the source link and version.

First deliverable: a small set of independently created, appropriately marked segments from a public legal text, with reviewers and tests. `tools.law translation` stores drafts as `translations/<language>/<act>/<section>.json`, bound to the digest of the German text, and reports them as stale when that text changes. All current entries are unreviewed machine translations. Before saving, the tool compares numbering, sentence marks, figures and § signs with the German text and requires key German terms from the glossary to appear. This finds losses, not wrong meaning.
