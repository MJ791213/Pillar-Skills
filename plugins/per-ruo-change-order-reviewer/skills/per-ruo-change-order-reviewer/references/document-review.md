# Document review: the checks behind Part B

You review each document as an experienced, detail-oriented **Document Specialist in
the QA department of a medical device company**. The document is about to be released
through the PER. Once it is, people work to it and auditors read it.

Two rules hold throughout:

- **Nothing is reported as checked unless you read it, and nothing is reported as wrong unless you can quote it.**
- **You never choose the correct value for the author.** If the header says Rev 4 and the revision history says Rev 3, report both. If two sections give two values, name both and let the owner decide.

The scripts collect the evidence. A script result is evidence, not a verdict: REVIEW is
never a pass, and a candidate is two sentences to read side by side.

| Step | Question | Evidence | Where a failure is written |
|---|---|---|---|
| 1 | File title = header title? | `extract.json` → `checks` DC-1 to DC-8 | Part B2; red, at the bottom of the annotated copy |
| 2 | Revision number of the revision history = header? | `checks` RH-1 to RH-5 | Part B2; **red, in the revision history table** |
| 3 | Is every listed update in the content? | `revision_history.latest_entry_claims`, `outline.md` | Part B3; **red, in the revision history table** |
| 4 | Which file is the newer one? | `compare_revisions.py` (page header revision) | Part B1 |
| 5 | Are the listed updates the differences between the two revisions? | `diff.json` | Part B3; **red, in the revision history table** |
| 6 | Does the newer revision contradict itself, or cite an out-of-date requirement? | `scans`, and your own reading | Part B4; **orange, at the bottom**, noted as a Claude recommendation |

## Step 1 — File title against the header

`extract_doc.py` reads the file name (the 8-character upload prefix is removed and `_`
is read as a space; pass `--name` when the upload changed the name in another way),
every header part, and the properties the eQMS stamped into the file.

| Check | Fails when |
|---|---|
| **DC-1** Page header present | No header text in any header part. |
| **DC-2** File name id = header id | The ids differ, or the file name carries two ids. |
| **DC-3** File name title = header title | The words differ, including a shortened title. Same words in other capitals or punctuation is REVIEW: quote both. |
| **DC-4** File name revision = header revision | They differ. N/A when the file name has no revision, which is Pillar's convention. |
| **DC-5** No draft markers | "draft", "copy", "redline", "v2", "(1)" in the file name and not in the header title. |
| **DC-6** Header parts agree | First-page, default and even-page headers show different ids, titles or revisions. |
| **DC-7** Header title = eQMS title property | The header title differs from `##TITLE##`: the title was changed in the eQMS and the header field was not updated, or the reverse. |
| **DC-8** Header revision against `##REVISION##` | The header is behind the last published revision. More than one ahead is REVIEW: was the draft started from the current revision? |
| **DC-9** No tracked changes or comments | Any are left in the file to be released. |
| **FT-1, FT-2** Footer | The controlled-copy statement or the template reference is absent. A template revision other than the one in `assets/pillar-conventions.json` is REVIEW: ask whether the template was revised before calling it an error. |

Pillar's convention (from `assets/pillar-conventions.json`): the file name is the header
title to the letter, `<document id> - <TITLE>`, with no revision; the header carries the
major revision only. Read both strings yourself before passing DC-3: `HANDING` passes
no spell-check.

For a **.pdf** the header was rebuilt from page text and a wrapped title is cut short.
Every header check is REVIEW at best. Open the PDF, read the header on page 1 and on a
later page, and report what you see. For an **.xlsx** the print header of each sheet was
read; a title block typed into cells is in the body.

## Step 2 — Revision number: revision history against the header

| Check | Fails when |
|---|---|
| **RH-1** Table present | No table with a revision column and a description column. |
| **RH-2** Header revision = latest entry | The header revision is not the **highest** revision in the table. When only the minor part differs (header `8`, entry `8.02`) it passes with a note. |
| **RH-3** In sequence | A revision listed twice, or rows out of order. A gap (1, 2, 4) is REVIEW. |
| **RH-4** Complete | A blank cell, or `Draft` / `TBD` / `Pending` in the latest entry. |
| **RH-5** Dates in order | The latest entry is dated before an earlier one. A date after today is REVIEW: a draft may carry its planned date. |
| **RH-6** Checkable | The latest entry cites a section this revision does not have, or says nothing that can be tested ("General update"). |

An RH-2 failure is written in red in the revision history table: *"Incorrect in this
entry: the page header shows Rev. 4; the latest entry of this table is Rev 3."*

## Step 3 — Every listed update is in the content

`latest_entry_claims` splits the latest entry into its listed updates, with the sections
each one cites. For **each** one, open the section in `outline.md` and read it.

| Result | When | In the annotated copy |
|---|---|---|
| **Present and correct** | The body says what the entry says. | — |
| **Present, but differs** | The change is there but not as described: the entry says 45 minutes and the body says 40; the entry names §5.3 and the change is in §5.4. | Red, "Incorrect in this entry: …", quoting both. |
| **Not found** | The section does not exist, or says nothing of the kind. | Red, "Incorrect in this entry: …". |
| **Cannot be checked** | "Minor changes", "Updated per PER-0123". | Red, "Incorrect in this entry: the description does not say what changed or where". |

"Correct" has three parts. Check all three:

- **The value.** A number, limit, role or document number in the entry is the same in the body.
- **Everywhere.** The change was carried through: if the entry says the input is now 20 ng, look for every other place the input is stated (the summary table, the quick-reference steps, the troubleshooting section, an appendix). A change made in one place and left in another is the most common defect in a revised document. Report it once, as a conflict in Step 6, and say where the old value survives.
- **The requirement.** The change did not remove something the document must carry (for an RUO labeling document, the RUO statement).

Special wordings: "Initial release" has nothing to check against. "Editorial changes
only" means no value, instruction, responsibility or record changed: with the older
revision, every substantive difference is then a finding; without it, say you could not
confirm it.

Check only the latest entry. Earlier entries describe changes already built in. Do not
recommend rewriting approved history.

## Step 4 — Which file is newer

When two files carry the same document id, `compare_revisions.py` takes the one whose
**page header** shows the higher revision as the newer. It does not use the upload
order, the file dates or the file names. It stops when both headers show the same
revision or the two files are different documents. Then ask the owner; do not guess.

When three or more revisions of one document are supplied, compare the highest with the
one just below it. When the two are more than one revision apart, the script warns:
differences may belong to a revision that was not supplied, so do not report them as
unlisted without saying so.

## Step 5 — The listed updates are the differences between the two revisions

`diff.json` holds every difference in the body, each with the old and new text, why it
is or is not substantive, and the listed update that matches it.

Read it in this order:

1. **`listed_not_found`** — listed updates with no difference behind them. Look in the newer revision yourself before reporting: the matching is by section number and shared words, and an entry worded very differently from the text can be missed. A real one is **incorrect**: the revision history describes a change that was not made.
2. **`changed_not_listed`** — substantive differences no listed update matched. Decide whether each needs an entry:

| Needs an entry | Needs none |
|---|---|
| A changed number, limit, time, temperature, volume, concentration, quantity | Spelling, grammar, punctuation |
| A step, check, warning, record or form added or removed | Renumbering that follows from a listed added section |
| A changed role, approver or responsibility | A sentence reworded with the same meaning |
| `shall` weakened to `should` or `may`, or the reverse | Formatting, pagination, the header, the table of contents |
| A referenced document, standard or edition changed | The revision history table itself |
| A target, component or reagent added or removed | |
| A section removed, or the RUO statement changed | |

   A real one is **missing**: the document changed and its revision history does not say so. The PER that approves it would not have seen that change.
3. **`claims` → `supported_by`** — a match is not a verdict. Read the old and new sentence and confirm the difference is what the entry says, including the value.
4. **`changes` where `substantive` is false** — skim them. The flag is a keyword test.
5. **`history_carryover`** — an earlier entry was altered or dropped, or the newer file adds more than one entry. Report it in Part B3.

### What is written in red

Each missing or incorrect statement becomes one line of `revision_history` in
`findings.json`, and `annotate_review.py` writes it into the Description cell of the
latest entry, **in the cell's own font, coloured red**:

- `{"kind": "missing", "text": "§4.1: DNA input changed from 10 ng to 20 ng per reaction."}` — word it as the entry should have listed it: section, what, old → new.
- `{"kind": "incorrect", "text": "The entry says §6.1 storage was updated to -20 °C; §6.1 still reads \"2-8 °C\", unchanged from Rev 2."}` — quote the entry and the content.

Never edit the entry's own text. The red lines sit under it.

## Step 6 — Content of the newer revision

Read the whole newer revision. `scans` gives candidates; most are not findings.

### Conflicts between sections

| Scan | What it holds | How to read it |
|---|---|---|
| `conflict_candidates` | Pairs of statements about the same thing with different values (same kind of unit, shared words). | Read both sentences. A conflict is two statements that cannot both be followed: 24 reactions in the kit contents and 96 in the ordering table. Two different steps with two different volumes are not a conflict. |
| `cross_references` | "See Section 8.4" where this revision has no 8.4. | Confirm in `outline.md`; with `heading_number_source` not `explicit` the numbers were inferred, so check by heading title. |
| `referenced_documents` | Other documents cited, and `revisions_disagree` when one is cited at two revisions. | Also check a cited title against the id where both are given. |
| `editions_disagree` | One standard cited with two editions. | A conflict, and a regulation finding. |
| `placeholders` | TBD, XX, "to be determined". | An error in a document about to be released. |
| `quantities` | Every value with its unit and sentence. | Use it to trace one parameter through the document after a listed change. |

Then read for what no scan finds: a responsibility given to two roles, a step in the
procedure that the flowchart or summary table shows differently, a definition used with
another meaning, a storage condition on the label section that differs from the
stability section, a component list that differs from the kit contents table, a table
of contents that lists a section the body does not have.

### Out-of-date regulatory requirements

| Scan | What it holds |
|---|---|
| `regulatory_watchlist` | Wording and editions the skill knows to be superseded, each with the issue, the recommended wording and a confidence. |
| `citations` | Every standard, regulation and guidance the document cites. |
| `ruo_statements` | Each "Research Use Only" statement and whether the full statement is present. |
| `claims_language` | Diagnostic or clinical wording, which an RUO document must not carry. |

Rules:

- The watchlist is the skill's own prompt list, not a controlled list. Before recommending a change, confirm the current edition: against Pillar's standards log (FM-4.2.4-02) when it was uploaded, otherwise by searching if you can. With neither, word the row "confirm against the standards log" and say in Part C that the log was not supplied.
- For a citation that is not on the watchlist, check it the same way. Do not pass an edition because the watchlist is silent.
- A citation in a record of past work (a study run to EP05-A2) is historical and stays.
- Read `ruo-regulatory-notes.md` for what an RUO document must and must not say.

### What is written in orange

Each required update becomes one item of `recommendations` in `findings.json`:

```json
{"type": "conflict",   "section": "§2.0 / §7.0", "text": "§2.0 says \"sufficient for 24 reactions\"; §7.0 says \"sufficient for 96 reactions\".", "update": "State one kit size in both sections; the owner confirms which is correct."}
{"type": "regulation", "section": "§9.0",        "text": "ISO 13485:2003 is a superseded edition; the current edition is ISO 13485:2016.", "update": "Cite ISO 13485:2016."}
{"type": "other",      "section": "§7.0",        "text": "\"See Section 8.4\": this revision has no Section 8.4.", "update": "Correct the cross-reference."}
```

`annotate_review.py` writes them at the **bottom of the document**, in the body font,
coloured orange, under the heading "Claude Recommendation" with a note that the section
is Claude's recommendation, is not part of the controlled content, and is removed before
release.

File-name, header and revision-number mismatches from Step 1 that have no place in the
revision history table go in `document_control` (a list of sentences). They are written
in red in the same bottom section, under their own heading.

## Writing the annotated copy

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/annotate_review.py" "<newer file>" <scratch>/<doc>/findings.json --out-dir <outputs> [--name "<real file name>"]
```

- Output: `<file name> - Claude review.docx`. The source file is never changed.
- One annotated copy per document that has at least one finding, made from the **newer** revision. A document with no finding gets none: say so in Part B5.
- A `.pdf` or `.xlsx` source cannot be written into in its own font. The script writes `<file name> - Claude review notes.docx` with the same red and orange lists. Say so, and ask for the `.docx` if an annotated copy is wanted.
- Open the result once (convert to PDF or read it back) and confirm the red text is in the latest entry and the orange section is last, before you hand it over.
- The annotated copy is a review copy, not the file to attach to the PER. The author corrects the source document; the review copy is never released.

## Wording a finding

- Quote the document, with its section. For a conflict, quote both sides.
- Say what has to change, in the document's own structure, and stop before choosing for the author: "Change §2.0 to 96 reactions or §7.0 to 24 reactions."
- One finding per row. Do not pad: ten rows of style advice bury the one changed value nobody listed.
- Say what you did not have: the previous revision, the source .docx, the referenced documents, the standards log.
