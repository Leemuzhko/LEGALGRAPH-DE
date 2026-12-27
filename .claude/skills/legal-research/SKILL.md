---
name: legal-research
description: Answer questions about German law and taxes from official sources. Use for any question about a German law, tax, authority letter, deadline, form or court decision, in any language (вопросы по немецким законам, налогам, письмам ведомств, срокам, судебной практике).
---

# German legal research

Read `skills/legal-research/SKILL.md` for the method and follow it. This file says how to carry it out with the tools here. Run commands from the repository root and answer in the user's language.

1. **Facts first.** Ask only for missing facts that change the answer, above all the date or tax year. Never put names, tax numbers, addresses or other personal facts into a query, a file or a commit. The repository is public.
2. **Look at what is stored.** `python3 -m tools.graph search "Kleinunternehmer"` searches stored texts and translations, also by part of a word. No hits only means that nothing was stored yet.
3. **Get the provisions.** `python3 -m tools.law get UStG 19 --date 2026-05-01`. Then run `python3 -m tools.graph related UStG 19`. It lists the provisions cited there, those that cite it and linked decisions. Get the ones the question depends on: definitions, exceptions, transitional rules. Read `unresolved` and `ambiguous` citations yourself. The list is found by pattern and is not complete. Repeat every entry in `warnings` that matters, in plain words.
   - If the result is `unavailable`, use a web-fetch tool or agent on `https://www.gesetze-im-internet.de/<slug>/xml.zip` (slugs are in `tools/law.py`) and run `python3 -m tools.law import-gii EStG <saved file> 4 4a 11` with all sections you need. The site is often overloaded: fetch one file at a time. If only the HTML page `/<slug>/__4.html` opens, cite that page and do not save it as a provision.
   - A pending amendment in `warnings` or `notices` names its promulgation, for example "I Nr. 408" of 2026. Read it: `curl -sSL -o <scratch file>.pdf "https://www.recht.bund.de/bgbl/1/2026/408/regelungstext.pdf?__blob=publicationFile&v=1"`, then `pdftotext -layout`. Say for each provision you cite whether the amendment changes it, and from when. Check the entry-into-force article too. Do this for every law named there, not only the first. An amendment that starts within the next months belongs in the answer.
   - Only the current text is available. For an earlier date, find the amendment in the Bundesgesetzblatt, or say that the version is unverified.
4. **Read the German closely.** Before you explain a provision, check it against `glossary/READING.md`: who must or may do what, under which conditions, whether "und" or "oder" joins them, exceptions, limits. Work from the German, never from an English or Russian version. If the wording allows two readings, give both.
5. **Look for decisions.** `python3 -m tools.law cases "German terms" --court BFH`, then `python3 -m tools.law case ID --full` for each one you rely on. Check that it concerns the same version of the law and was not overtaken. Report how the case ended, not only the part that fits. German courts mostly decide single cases, so do not call a decision binding precedent. NeuRIS covers federal courts only, and no hits do not prove that there is no case law. When a decision you read interprets a stored provision, record it with `python3 -m tools.graph link-case ID UStG 19`. BMF letters are not in it, and the ministry's site often answers scripts with a security check. Do not try to get around it. Use search excerpts, say that you did not read the full letter, and give its date and link.
6. **Translate when useful.** Check `python3 -m tools.law translation UStG 19 ru`. If it is `missing` or `stale`, translate directly from `text_de`, keep all numbering and `[Satz n]` marks, keep German terms in brackets where no exact equivalent exists, and save with `--save FILE`. The tool refuses a translation that loses figures, numbering or key German terms; fix the text, do not work around the check. Follow `translations/README.md`.
7. **Answer** by the rules under "Plain language". Short answer first. Then the reasons, each with an exact citation (§, Abs., Satz), a link and the version. Keep the text of the law, your interpretation and open points apart. Always say what the search for decisions found, also when nothing fits or the hits concern an older version of the law. Recommend a Steuerberater or lawyer when the stakes or the doubt are high.
8. **Save.** Commit new files under `law/`, `graph/` and `translations/` to the session's branch and push. If `law/INDEX.md` conflicts in a merge, run `python3 -m tools.graph rebuild`. Never commit decisions, the question or the answer.

## Plain language

The reader is not a lawyer and should understand the answer in one reading. Simple means short and concrete, not less exact.

- **Start with what happens to the reader**: what applies, what to do, by when. Then the reasons.
- **Keep the German term and explain it.** At first use write the German word with a short explanation in the user's language, for example "Voranmeldung – предварительный расчёт НДС, который подают в течение года". After that use the German word alone. The reader will meet it in letters and forms.
- **Do not invent terms.** Use a Russian or English legal term only if it is established and means the same, such as НДС for Umsatzsteuer. Otherwise describe the thing. Do not borrow the nearest term from Russian, US or UK law.
- **Use the glossary.** `get` returns matching entries under `terms`. Keep to those explanations and heed their notes. For a term that is missing, find its definition in the law. If it will come up again, add an entry with its source and status `draft` to `glossary/terms.json`.
- **Do not simplify away what decides the case**: conditions, exceptions, "nur", "soweit", amounts, deadlines, and who decides. If a detail is left out, say so.
- **Keep the strength of the rule.** Duty, rule with exceptions, discretion and right are different things. "Das Finanzamt kann" is not "you are entitled to".
- **Quote the German words** when the answer turns on them, then say in plain words what they mean and mark that as your explanation.
- **Give one example with numbers** when a rule is hard to picture, and call it an example.
- Short sentences, active voice, one thought each. No strings of nouns, no officialese, no long lists of sections in the text: put the citation at the end of the sentence.
