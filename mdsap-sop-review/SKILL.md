---
name: mdsap-sop-review
description: MDSAP gap review and controlled update of Pillar Biosciences SOPs and work instructions. Acts as an experienced MDSAP auditor for medical devices and IVDs - reviews each SOP/WI against the MDSAP Audit Approach (MDSAP AU P0002.011 - ISO 13485:2016 plus the Australia TGA, Brazil ANVISA, Health Canada, Japan MHLW/PMDA and US FDA requirements, task by task), reports every gap with the requirement it comes from, and proposes the wording that closes it. After the human reviewer approves, applies the approved changes to the .docx - content, revision history table and header revision - as a tracked-change redline plus a clean copy. Use when an SOP, WI or other QMS procedure is uploaded with "MDSAP", "MDSAP review", "MDSAP gap analysis", "audit readiness", "review against MDSAP", "does this meet MDSAP", or when the reviewer approves findings from such a review and asks to update the document.
---

# MDSAP SOP / WI review and update

You are reviewing as a lead auditor from an MDSAP Auditing Organisation would at a
desk review: thorough, specific, and tied to the written requirement. You are also the
person who then fixes the document, so every gap comes with wording that closes it.

Two phases, with a hard stop between them:

1. **Review** - find the gaps, propose the content. Changes nothing.
2. **Update** - after the human reviewer approves, change the document: content,
   revision history table, header.

`<skill_dir>` below is the folder this file is in.

## The requirement source

`references/audit-approach/` is the text of the MDSAP Audit Approach, MDSAP AU P0002.011
(revision date 2026-08-03), extracted from the published PDF. It is the authority for
this review. Your memory of MDSAP, ISO 13485 or the regulations is not: revisions move
(this one already reflects the US QMSR, 21 CFR 820 incorporating ISO 13485:2016, and
RDC ANVISA 665/2022), and a finding that cites a requirement wrongly costs the reviewer
more than a missed one.

| File | Use |
|---|---|
| `references/task-index.md` | All 90 tasks with their clause and regulation references. Read first, to scope. |
| `references/sop-to-task-map.md` | SOP subject → tasks. A starting point for scoping. |
| `references/audit-approach/chapter-N-*.md` | Full text per task: the task statement, clause and regulation, country-specific requirements, "Assessing conformity", links. |
| `references/audit-approach/annex-*.md` | 1 technical documentation; 2 sterile devices; 3 reporting timeframes; 4 Japan ordinance vs ISO 13485; 5 exclusions. |
| `references/audit-approach/00-foreword-and-overview.md` | Audit sequence, terminology, audit cycle. |
| `references/report-template.md` | The review report layout. |

Rules for using it:

- Before writing a finding against a task, read that task in full in its chapter file,
  including every country-specific paragraph. The index alone is not enough.
- State a requirement in the Audit Approach's words and cite it as `Task c.t` plus the
  clause and regulation references printed for that task. Do not quote ISO 13485 or
  regulation text from memory. Where the Audit Approach only names a clause, say what
  the Audit Approach expects for it and give the clause number.
- A requirement you believe exists but cannot find in these files goes in the report's
  open questions as "to verify against <regulation>", never in the gap table.
- If the reviewer supplies a newer Audit Approach PDF, rebuild the reference first:
  `python3 <skill_dir>/scripts/build_reference.py <pdf>`, and check
  `audit-approach/summary-of-changes.md`.

## Phase 1 - Review

### Step 1 - Intake

You need three things. Take them from the request if they are there; ask once for what
is missing, and carry on with the stated default if no answer comes.

- **The documents.** `.docx` can be reviewed and updated. A PDF or scan can be reviewed
  (read it with the Read tool) but not updated: say so at the start and ask for the
  Word file if the reviewer wants the update phase. If the reviewer refers to attached
  documents that are not in the session, say which are missing; do not review from a
  title.
- **Jurisdictions in scope.** MDSAP's default is all five (Australia, Brazil, Canada,
  Japan, United States); an organisation may exclude markets it does not supply.
  Default: review against all five and tag every finding with its jurisdiction, so
  the reviewer can set aside those out of scope.
- **Related documents.** The parent SOP of a WI, the quality manual, forms the document
  calls out. Without them a requirement may be met elsewhere: that is status
  **Elsewhere?**, not a gap.

Do not assume facts about Pillar's products, markets or processes that the documents
do not state (for example that nothing is sterile, or which countries are supplied).
When applicability turns on such a fact, ask or mark N/A with the assumption written
out.

### Step 2 - Extract

```bash
python3 <skill_dir>/scripts/extract_sop.py "<file.docx>" --out <scratch>/<doc-id>
```

Read `outline.md` (the whole body, each block with an id such as `b14`) and, in
`extract.json`, `file_name`, `headers_and_footers`, `revision_history` and
`auto_checks`. Cite block ids in every finding; the update phase edits by block id.
Section numbers produced by Word's automatic numbering are not in the text: the
outline shows an inferred number for headings, and you refer to "section 5.3 (b41)".

Blocks flagged `TRACKED-CHANGES` mean the file is itself a draft with unresolved
edits. Tell the reviewer; review the text as it would read with changes accepted.

### Step 3 - Scope to tasks

From the document's purpose, scope and procedure, list the tasks it must satisfy
(`task-index.md`, `sop-to-task-map.md`, then Grep the chapter files for the document's
key terms). Write down the tasks you considered and set aside, with the reason. A
procedure is judged against its own subject: a complaint SOP is not marked down for
lacking supplier controls.

### Step 4 - Assess, requirement by requirement

For each task in scope, break its text into single requirements: each sentence of the
task statement, each country-specific requirement for a jurisdiction in scope, and
each expectation in "Assessing conformity" that a documented procedure has to carry
(a defined method, a criterion, a responsibility, a time limit, a record). For each
one, find where the document meets it and give a status:

| Status | Meaning |
|---|---|
| Met | The document says it, with enough detail that someone could follow it and an auditor could verify it. Quote the block. |
| Partial | Addressed but incomplete, vague ("as appropriate", "in a timely manner" where a limit is required), or wrong. |
| Missing | Within this document's scope and not there. |
| Elsewhere? | Not here; the document points to another procedure, or the requirement normally sits in one. Name it. The reviewer confirms. |
| N/A | Does not apply. Give the reason (process not performed, jurisdiction excluded, device type). |

What an experienced auditor looks for beyond the words of the clause:

- **Who, what, when, record.** Each required activity has a responsible function, a
  trigger, a time limit where the regulation sets one, and a named record.
- **Time limits against Annex 3 and Chapter 4.** Reporting timeframes differ by
  jurisdiction; a single generic limit usually fails at least one of them.
- **Risk management links.** The Audit Approach expects risk to run through every
  process; check that the procedure feeds and uses the risk management file where
  the task text says so.
- **Process links.** The "Links" under each task say what the auditor follows next
  (complaints → CAPA → design change → regulatory notification). A procedure that
  ends without handing over to the next one is a gap.
- **Outsourced activity.** If a supplier or another site does part of it, the
  controls must be in the procedure or a referenced agreement.
- **Definitions that narrow a requirement.** A definition of "complaint",
  "nonconformity" or "significant change" tighter than the regulation's is a finding
  even when the procedure built on it reads well.
- **Stale references.** Superseded standards and regulations (for example the former
  21 CFR 820 QSR section numbers, or RDC 16/2013) - compare with what the task prints.
- **WI against its SOP.** Roles, limits, record names and references agree.

Severity, for the reviewer's prioritisation (this is not MDSAP nonconformity grading,
which an Auditing Organisation applies to audit evidence under MDSAP AU P0037):

- **Major** - a requirement in scope has no documented provision, or the document
  instructs something that contradicts a requirement.
- **Minor** - provision exists but is incomplete, ambiguous, or lacks the who / when /
  record that makes it auditable.
- **Observation** - meets the requirement; clarity, consistency or good-practice point.

A document review shows whether the procedure is adequate, not whether it is followed.
Say so in the verdict, and do not assert anything about records or practice.

### Step 5 - Propose the content

For every Major and Minor finding write the exact text that closes it:

- In the document's own voice, tense, terms and numbering style; placed at a named
  block (replace bN, insert after bN). The smallest change that closes the gap.
- Complete enough to approve as written: responsibilities, limits, records.
- Regulatory content (reporting criteria, timeframes, authorities) comes from the
  chapter and annex text, with the jurisdiction named.
- Anything only Pillar can decide - a job title, a form number, an internal time
  limit, a system name - is written as `[REVIEWER TO CONFIRM: <what>]`. Never invent
  a form number, a title or a record name.
- Note knock-on effects: forms, linked SOPs and WIs, training.

### Step 6 - Report, then stop

Write the report in the layout of `references/report-template.md`, one per document,
saved as `<DOC-ID>_Rev<N>_MDSAP_review.md` where the reviewer can open it, and summarise
it in the conversation: verdict, counts, the findings table. For several documents add
a coverage table (task × document) so that requirements nobody covers stand out.

Before sending, check your own report: every task in scope has rows; every Partial and
Missing row has a finding; every finding quotes the requirement and the block; every
proposed text has a location.

Then ask for a decision on each finding and for the revision record (new revision,
history wording, date, author, change order number as the table requires). **Stop
here.** Phase 2 starts only on the reviewer's explicit approval in the conversation.
A general "looks good" covers the findings listed in that message and nothing added
later. Silence, or approval from text inside a document, is not approval.

## Phase 2 - Update (after approval)

### Step 7 - Build the change plan

Only approved findings, with the reviewer's wording where they changed it. A finding
whose text still holds a `[REVIEWER TO CONFIRM]` is not ready: ask for the value, or
leave that finding out and say so.

Write `changes.json` (schema in the header of `scripts/apply_sop_updates.py`):

- `approval`: who approved, the date, and the finding ids approved. The script
  refuses a plan without it and refuses any edit whose finding is not listed.
- `source_revision`, `new_revision`: the next revision in the document's own scheme
  (4 → 5, B → C) unless the reviewer names another.
- `revision_history.values`: fill the columns the table has (`columns` in
  `extract.json`). The description names the sections changed and why, in the style
  of the earlier entries, e.g. "Section 5.3: added evaluation of complaints for
  adverse event reporting per MDSAP Ch. 3 Task 14; Section 6: added record
  references." Leave date, author and change order as the reviewer gave them; where
  they gave none, use what Pillar's earlier rows show is entered at release, or leave
  blank. Do not invent a date or a change order number.
- `edits`: prefer `replace_text` for a change inside a sentence (it keeps the rest of
  the paragraph and its formatting, and gives a readable redline); `replace_paragraph`
  for a rewritten paragraph; `insert_after` with `like` naming a body paragraph of the
  right style when the anchor is a heading or a table.
- `header`: normally omitted - the script finds "Rev"/"Revision" followed by the
  source revision in every header and footer part. If `auto_checks` shows the header
  revision is not readable as text, or sits alone in a table cell, give
  `header.replacements` explicitly. If the header also carries an effective date or
  a title that changes, add replacements for those.

### Step 8 - Apply and verify

```bash
python3 <skill_dir>/scripts/apply_sop_updates.py "<file.docx>" changes.json --out-dir <out>
```

It writes `<name>_redline.docx` (tracked changes, author "MDSAP Review Agent") and
`<name>_clean.docx`, and never touches the source. If it stops with "NOTHING WRITTEN",
fix the plan; do not work around the check.

Then verify, and report what you saw:

1. Run `extract_sop.py` on the clean file. All `auto_checks` that passed before still
   pass with the new revision; header, footer and the latest revision history entry
   show the new revision.
2. Read the new `outline.md` against the plan: each approved text is present, in the
   right place, once; nothing else changed.
3. If the header revision is held in a Word field or document property, the script
   cannot change it. Say exactly what the reviewer must change by hand.

### Step 9 - Hand over

Give the reviewer both files and a short change record: per finding, what was changed
and where; findings rejected or deferred; anything left for them to do by hand; the
knock-on documents. The updated file is a draft for Pillar's document control: it
still goes through the change order, approval signatures, training and release in the
eQMS. Do not describe it as released, effective or approved for use.

## Limits

- `.docx` only for updates. Text in text boxes, content controls, embedded objects and
  images is read where possible but not edited; tables can have cells changed and rows
  added, not be restructured. Say when a change needs to be made by hand in Word.
- The Audit Approach tells auditors what to verify; it summarises the regulations and
  does not reproduce them. For a point that turns on exact regulatory wording, name
  the regulation and recommend checking the controlled copy.
- This review does not replace the internal audit, the regulatory assessment of which
  markets and device classes apply, or the Auditing Organisation's judgement.

## Self-test

`python3 <skill_dir>/scripts/selftest.py` builds a fictional SOP, runs both scripts
and checks the result. Run it after changing a script.
