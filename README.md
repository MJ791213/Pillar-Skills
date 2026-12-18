# Pillar-Skills

Claude skills for Pillar Biosciences document-control workflows.

| Skill | What it does |
|---|---|
| [`mdsap-sop-review`](plugins/mdsap-sop-review/skills/mdsap-sop-review/SKILL.md) | Reviews an SOP or work instruction as an MDSAP auditor would: gap analysis against the MDSAP Audit Approach (ISO 13485:2016 and the Australia, Brazil, Canada, Japan and US requirements), proposed wording for every gap, and, after the reviewer approves, an updated .docx with content, revision history and header revision changed (redline and clean copy). |
| [`per-ruo-change-order-reviewer`](plugins/per-ruo-change-order-reviewer/skills/per-ruo-change-order-reviewer/SKILL.md) | Fills in the PER (Pillar's RUO Change Order: Title, Associations, Description, Effective From / To dates, Q1–Q8) from the documents the PER releases, and reviews each document as a QA Document Specialist: file title against header, header revision against the revision history, every listed update verified in the content, old revision compared with new, conflicts between sections, out-of-date regulatory requirements. Returns an annotated copy with revision history errors in red and Claude's recommendations in orange. |
| [`label-spec-review`](label-spec-review/SKILL.md) | Reviews a label specification (LB-xxxx) to check that the symbols are correct, Section 2 and the label artwork agree in both directions, and the LB#/revision matches across the header, Section 2 and the artwork. Produces a findings report. |

## per-ruo-change-order-reviewer quick start

A QA/RA expert and QA Document Specialist for the PER, the change order Pillar uses for
research-use-only (RUO) products. Upload the documents planned for the PER (the new
revision of each, and the old revision when there is one) and ask to "fill in the PER".

You get three things:

1. **The completed PER form**, field by field in the form's own wording
   ([layout](plugins/per-ruo-change-order-reviewer/skills/per-ruo-change-order-reviewer/assets/output-template.md)).
   Effective From Date is the date the owner checked the document out; Effective To Date
   is the date the owner expects the PER to be approved. Give both when you ask, or the
   skill asks for them.
2. **A document review** of every file
   ([the checks](plugins/per-ruo-change-order-reviewer/skills/per-ruo-change-order-reviewer/references/document-review.md)):
   file title against the header, header revision against the revision history table,
   every listed update found in the content, the old revision compared with the new one
   (the newer file is told from the revision in the page header), conflicts between
   sections, and regulatory requirements that are out of date.
3. **An annotated copy** of each document that has a finding. The source file is never
   changed.

| Colour | What | Where |
|---|---|---|
| Red | Statements missing from the revision history, or incorrect in it | In the revision history table, under the latest entry, in the table's own font |
| Red | File name, header and revision-number mismatches | At the bottom, under "Document control findings" |
| Orange | Required updates to the content (conflicts, regulatory requirements, other) | At the bottom, under "Claude Recommendation", noted as a Claude recommendation |

```bash
pip install python-docx openpyxl pypdf
S=plugins/per-ruo-change-order-reviewer/skills/per-ruo-change-order-reviewer/scripts
python3 $S/extract_doc.py "UM-0000 - TITLE.docx" --out out/new
python3 $S/extract_doc.py "old/UM-0000 - TITLE.docx" --out out/old
python3 $S/compare_revisions.py out/new/extract.json out/old/extract.json --out out/cmp
python3 $S/annotate_review.py "UM-0000 - TITLE.docx" findings.json --out-dir out/annotated
python3 $S/selftest.py      # end-to-end check on a fictional manual with planted defects
```

A `.docx` gives exact results. A `.pdf` or `.xlsx` is read as text: its header checks
are confirmed by eye, and its findings are written to a separate notes file.

Two files to keep current:
[`pillar-conventions.json`](plugins/per-ruo-change-order-reviewer/skills/per-ruo-change-order-reviewer/assets/pillar-conventions.json)
(template revision and footer statement: update it when Form-0001 is revised) and
[`regulatory-watchlist.json`](plugins/per-ruo-change-order-reviewer/skills/per-ruo-change-order-reviewer/assets/regulatory-watchlist.json)
(superseded editions and retired wording: a prompt list, not a controlled list).

Install it the same way as the plugin below:

```
/plugin marketplace add MJ791213/Pillar-Skills
/plugin install per-ruo-change-order-reviewer@pillar-skills
```

For the Claude apps, upload `plugins/per-ruo-change-order-reviewer` as a zip.

## mdsap-sop-review quick start

An MDSAP auditor for SOPs and work instructions. It works in two phases with the
human reviewer's approval between them.

1. **Review** - upload the SOP/WI (`.docx`) and ask for an "MDSAP review". The skill
   reads the document, works through the applicable tasks of the MDSAP Audit Approach
   (MDSAP AU P0002.011, text in
   [`references/audit-approach/`](plugins/mdsap-sop-review/skills/mdsap-sop-review/references/audit-approach)),
   and returns a gap report with proposed wording for each gap
   ([layout](plugins/mdsap-sop-review/skills/mdsap-sop-review/references/report-template.md)).
2. **Update** - reply with the findings you approve and the revision details. The
   skill then writes a tracked-change redline and a clean copy with the content,
   the revision history table and the header revision updated. The source file is
   never changed, and nothing is written without an approval on record.

```bash
pip install python-docx
python3 plugins/mdsap-sop-review/skills/mdsap-sop-review/scripts/extract_sop.py "SOP-0000 Title Rev 4.docx" --out review_out
python3 plugins/mdsap-sop-review/skills/mdsap-sop-review/scripts/apply_sop_updates.py "SOP-0000 Title Rev 4.docx" changes.json --out-dir updated
python3 plugins/mdsap-sop-review/skills/mdsap-sop-review/scripts/selftest.py      # end-to-end check on a fictional SOP
```

When MDSAP publishes a new Audit Approach, rebuild the reference from the PDF
(needs `pdftotext`):

```bash
python3 plugins/mdsap-sop-review/skills/mdsap-sop-review/scripts/build_reference.py MDSAP_AU_P0002.pdf
```

The plugin also carries the same reviewer as a subagent,
[`mdsap-sop-reviewer`](plugins/mdsap-sop-review/agents/mdsap-sop-reviewer.md), for
reviewing several documents in parallel (one agent per document).

### Installing the plugin

In Claude Code, from this repository:

```
/plugin marketplace add MJ791213/Pillar-Skills
/plugin install mdsap-sop-review@pillar-skills
```

For the Claude apps, upload `plugins/mdsap-sop-review` as a zip the same way the
other Pillar plugins were added.

## label-spec-review quick start

```bash
pip install python-docx
python3 label-spec-review/scripts/extract_label_doc.py LB-0669.docx --out review_out
```

Then ask Claude to "review the label spec". The skill reads `review_out/extract.json`, inspects
the exported artwork image, and writes a report like
[`examples/LB-0669-Rev1-review.md`](label-spec-review/examples/LB-0669-Rev1-review.md).
