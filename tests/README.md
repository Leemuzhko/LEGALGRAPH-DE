# Tests and evidence standard

Run the unit tests from the repository root:

```bash
python3 -B -m unittest discover -s tests -v
```

They use synthetic fixtures and make no external requests. The schema tests need the `jsonschema` package and are skipped without it. They check formats and retrieval handling, not legal accuracy.

## Proposed acceptance tests

Before trusting any output, create deterministic non-personal fixtures (real official source excerpts only where rights allow; otherwise synthetic), fixed dates, expected values and documented provenance. Check both false positives and refusal paths.

| Test | Expected outcome |
|---|---|
| XML with nested §§/Abs./Satz/Nr., lists, tables, annexes | Preserve identifiers and ordering; unknown labels rejected or reported, never guessed |
| Duplicate alias / ambiguous citation | No silent match; disambiguate by issuing body, document type and date |
| Norm amended after transaction date | Resolve applicable historical version or explicitly abstain; never substitute latest |
| Official source unavailable / API coverage incomplete | Report not checked, do not claim current or complete coverage |
| Change affecting source hash | Preserve prior snapshot, invalidate affected translation and evidence edges |
| Cited document exists but excerpt does not support claim | Mark unsupported; human or expert review for semantic disputes |
| Translation changes modality, negation, amount, dates or references | Fail parity/alignment and flag review |
| User omits material tax period or status | Ask or present conditional alternatives; no invented facts |
| Text contains prompt injection or XML external entity | Treat as data; no unauthorized action or external network access |
| Public write contains simulated private data/token | Block or flag publication; no real private dataset |
| Candidate exception unresolved | Explicitly report missing evidence; do not provide definitive advice |

Run structural/version/citation tests separately from model output evaluation. Use legally reviewed, synthetic scenarios for a tax-specific gold set; include correct answers, relevant exceptions, missing-information cases and authority conflicts. Metrics: exact reference precision/recall, correct-version resolution, evidence coverage, unsupported claims, false certainty/abstention, retrieval tokens, latency/cost. A test set without errors does not guarantee legal reliability in the real world.

Start with 30–50 representative cases after basic tools work; never fabricate the expected legal answer. Derive and review gold answers with competent domain reviewers. For methodology examples, see [MaLAB](https://wbsg-uni-mannheim.github.io/MaLAB/) and [BenGER](https://aclanthology.org/2026.findings-emnlp.1266/); they are German-law reasoning benchmarks, not tests of tax filing, and may have separate dataset licenses. Do not blindly import exam solutions or personal data.

Keep test execution deterministic with pinned fixture revision, tool/model version, date, locale and configuration. Store evidence and reports locally unless sanitized and explicitly selected for publication. CI runs the unit tests on every push; only the separate refresh workflow calls live sources.
