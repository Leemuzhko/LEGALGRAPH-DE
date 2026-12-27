---
name: legal-research
description: Answer questions about German law and taxes from official sources. Use for any question about a German law, tax, authority letter, deadline, form or court decision, in any language (вопросы по немецким законам, налогам, письмам ведомств, срокам, судебной практике).
---

# German legal research

Read `skills/legal-research/SKILL.md` for the method and follow it. This file says how to carry it out with the tools here. Run commands from the repository root and answer in the user's language.

1. **Facts first.** Ask only for missing facts that change the answer, above all the date or tax year. Never put names, tax numbers, addresses or other personal facts into a query, a file or a commit. The repository is public.
2. **Look at what is stored.** `python3 -m tools.graph search "Kleinunternehmer"` searches stored texts and translations, also by part of a word. No hits only means that nothing was stored yet.
3. **Get the provisions.** `python3 -m tools.law get UStG 19 --date 2026-05-01`. Then run `python3 -m tools.graph related UStG 19`. It lists the provisions cited there, those that cite it and linked decisions. Get the ones the question depends on: definitions, exceptions, transitional rules. Read `unresolved` and `ambiguous` citations yourself. The list is found by pattern and is not complete. Repeat every entry in `warnings` that matters, in plain words.
   - If the result is `unavailable`, use a web-fetch tool or agent on `https://www.gesetze-im-internet.de/<slug>/xml.zip` (slugs are in `tools/law.py`) and run `python3 -m tools.law import-gii EStG <saved file> 4`. If only the HTML page `/<slug>/__4.html` opens, cite that page and do not save it as a provision.
   - Only the current text is available. For an earlier date, find the amendment in the Bundesgesetzblatt, or say that the version is unverified.
4. **Look for decisions.** `python3 -m tools.law cases "German terms" --court BFH`, then `python3 -m tools.law case ID --full` for each one you rely on. Check that it concerns the same version of the law and was not overtaken. German courts mostly decide single cases, so do not call a decision binding precedent. NeuRIS covers federal courts only, and no hits do not prove that there is no case law. When a decision you read interprets a stored provision, record it with `python3 -m tools.graph link-case ID UStG 19`. BMF letters are not in it; look on the ministry's site.
5. **Translate when useful.** Check `python3 -m tools.law translation UStG 19 ru`. If it is `missing` or `stale`, translate directly from `text_de`, keep all numbering and `[Satz n]` marks, keep German terms in brackets where no exact equivalent exists, and save with `--save FILE`. Follow `translations/README.md`.
6. **Answer.** Short answer first. Then the reasons, each with an exact citation (§, Abs., Satz), a link and the version. Keep the text of the law, your interpretation and open points apart. Recommend a Steuerberater or lawyer when the stakes or the doubt are high.
7. **Save.** Commit new files under `law/`, `graph/` and `translations/` to the session's branch and push. If `law/INDEX.md` conflicts in a merge, run `python3 -m tools.graph rebuild`. Never commit decisions, the question or the answer.
