# Generic administrative and tax workflows

Workflow descriptions help users understand requirements and assemble information for official forms, not decide individual legal entitlement. Prefer official procedure/form instructions and the underlying legal sources. Keep workflows generic, year/version-scoped and extensible. No case files or submitted forms in Git.

## Draft procedure record

- workflow_id, title_de, title_ru, title_en, jurisdiction and authority;
- scope and applicability prerequisites; unknowns that require verification;
- source law/administrative instructions/form ID, version and period;
- required versus optional documents and data fields;
- sequence of informational/preparation steps, deadline rule with citation and date inputs, consequences/alternatives; not a hardcoded deadline without context;
- known exceptions, missing-source conditions, escalation path;
- review status, reviewed_on, dependencies and change invalidation.

## Initial candidate workflows (not validated)

- Find the competent authority and understand a tax registration questionnaire.
- Read a tax-office letter, distinguish document type/status, identify any stated response time and relevant governing provisions.
- Prepare an EÜR research checklist and match a hypothetical field to a verified official instruction for the specified year.
- Understand the scope of VAT reporting and invoice evidence for a defined scenario; query the applicable regime and special cases before conclusions.
- Understand generic amendment/objection procedures; verify jurisdiction, service date, deadline rules, exceptions and ask for review before legal commitments.

The toolkit may generate checklists and drafts only. Filing and payments are out of scope. See [ELSTER developer information](https://www.elster.de/elsterweb/infoseite/entwickler) for a future, independently reviewed integration, not an instruction to submit.
