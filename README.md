# Pillar-Skills

Claude skills for Pillar Biosciences document-control workflows.

| Skill | What it does |
|---|---|
| [`mdsap-sop-review`](plugins/mdsap-sop-review/skills/mdsap-sop-review/SKILL.md) | Reviews an SOP or work instruction as an MDSAP auditor would: gap analysis against the MDSAP Audit Approach (ISO 13485:2016 and the Australia, Brazil, Canada, Japan and US requirements), proposed wording for every gap, and, after the reviewer approves, an updated .docx with content, revision history and header revision changed (redline and clean copy). |
| [`label-spec-review`](label-spec-review/SKILL.md) | Reviews a label specification (LB-xxxx) to check that the symbols are correct, Section 2 and the label artwork agree in both directions, and the LB#/revision matches across the header, Section 2 and the artwork. Produces a findings report. |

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
