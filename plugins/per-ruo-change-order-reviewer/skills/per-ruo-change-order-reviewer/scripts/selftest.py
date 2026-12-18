#!/usr/bin/env python3
"""End-to-end check of the PER document review scripts on made-up documents.

    python3 selftest.py [--keep <dir>]

Builds two revisions of a fictional RUO user manual (UM-9999; not a Pillar document) with
planted defects, runs extract_doc.py, compare_revisions.py and annotate_review.py, and
asserts that every planted defect is found and that the annotated copy carries the red and
orange text where the skill says it goes. Run it after changing any script.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import docx
from docx.oxml.ns import qn
from docx.shared import Pt

HERE = Path(__file__).resolve().parent
TITLE = "UM-9999 - EXAMPLE RUO PANEL USER MANUAL"


def build(path, rev, header_title=TITLE, header_rev=None):
    d = docx.Document()
    d.styles["Normal"].font.name = "Arial"
    d.styles["Normal"].font.size = Pt(10)
    sec = d.sections[0]
    t = sec.header.add_table(1, 3, width=docx.shared.Inches(6))
    t.rows[0].cells[0].text = "EXAMPLE CO."
    t.rows[0].cells[1].text = header_title
    p = t.rows[0].cells[2].paragraphs[0]
    p.add_run("Rev. ")                       # split over two runs, as Word often does
    p.add_run(str(header_rev or rev))
    sec.footer.paragraphs[0].text = ("Distributed Electronically / Hardcopy is Uncontrolled   "
                                     "Doc. Template Form-0001 Rev. 10")
    new = rev >= 3
    d.add_paragraph("1.0 PURPOSE")
    d.add_paragraph("This manual describes the use of the Example RUO Panel. For Research Use Only. "
                    + ("" if new else "Not for use in diagnostic procedures."))
    d.add_paragraph("2.0 KIT CONTENTS")
    d.add_paragraph("Each kit contains reagents sufficient for 24 reactions of library preparation.")
    d.add_paragraph("4.0 SAMPLE REQUIREMENTS")
    d.add_paragraph("4.1 DNA Input")
    d.add_paragraph(f"The recommended DNA input is {'20' if new else '10'} ng per reaction.")
    d.add_paragraph("5.0 PROCEDURE")
    d.add_paragraph("5.2 Hybridization")
    d.add_paragraph(f"Incubate the plate at 65 °C for {'45' if new else '30'} minutes.")
    d.add_paragraph("The operator shall seal the plate before incubation.")
    d.add_paragraph("6.0 STORAGE")
    d.add_paragraph("6.1 Storage Conditions")
    d.add_paragraph("Store all kit components at 2-8 °C upon receipt.")
    d.add_paragraph("7.0 ORDERING INFORMATION")
    d.add_paragraph("The kit contains reagents of library preparation sufficient for 96 reactions. "
                    + ("The panel can be used to diagnose patients. " if new else "") + "See Section 8.4 for details.")
    if new:
        d.add_paragraph("9.0 REFERENCES")
        d.add_paragraph("Design controls follow 21 CFR 820.30 and ISO 13485:2003.")
    d.add_paragraph("10.0 REVISION HISTORY")
    rows = [["1", "Initial release.", "2024-01-10", "A. Author"],
            ["2", "Section 6.1: Clarified storage conditions.", "2025-02-11", "A. Author"]]
    if new:
        rows.append(["3", "Section 5.2: Changed incubation time from 30 minutes to 45 minutes. "
                          "Section 6.1: Updated storage temperature to -20 °C. Added Section 9.0 References.",
                     "2026-11-30", "B. Editor"])
    h = d.add_table(len(rows) + 1, 4)
    for c, v in enumerate(["Rev", "Description", "Date", "Name"]):
        h.rows[0].cells[c].text = v
    for r, row in enumerate(rows, 1):
        for c, v in enumerate(row):
            cell = h.rows[r].cells[c]
            cell.text = ""
            run = cell.paragraphs[0].add_run(v)
            run.font.name, run.font.size = "Calibri", Pt(9)     # the table's own font
    d.save(path)


def run(*args, ok=True):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)
    if (r.returncode == 0) != ok:
        sys.exit(f"FAILED: {' '.join(map(str, args))}\n{r.stdout}\n{r.stderr}")
    return r.stdout + r.stderr


def checks(extract):
    return {c["id"]: c["result"] for c in extract["checks"]}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep")
    a = ap.parse_args()
    tmp = Path(a.keep) if a.keep else Path(tempfile.mkdtemp())
    (tmp / "old").mkdir(parents=True, exist_ok=True)
    (tmp / "new").mkdir(parents=True, exist_ok=True)
    old = tmp / "old" / f"{TITLE}.docx"
    new = tmp / "new" / f"a1b2c3d4-{TITLE.replace(' ', '_')}.docx"      # as an upload renames it
    build(old, 2)
    build(new, 3)
    print(run(HERE / "extract_doc.py", old, "--out", tmp / "x_old", "--today", "2026-12-18"))
    print(run(HERE / "extract_doc.py", new, "--out", tmp / "x_new", "--today", "2026-12-18"))
    eo = json.loads((tmp / "x_old" / "extract.json").read_text())
    en = json.loads((tmp / "x_new" / "extract.json").read_text())

    # --- step 2 and 3: file name, header, revision history
    assert en["file_name"]["real_name"] == f"{TITLE}.docx", en["file_name"]
    assert en["identity"] == {"document_id": "UM-9999", "title": TITLE, "revision": "3", "revision_source": "header"}, en["identity"]
    for e in (eo, en):
        c = checks(e)
        assert c["DC-2"] == c["DC-3"] == "PASS" and c["DC-4"] == "N/A" and c["DC-5"] == "PASS", c
        assert c["RH-1"] == c["RH-2"] == c["RH-3"] == c["RH-4"] == c["RH-5"] == "PASS", c
        assert c["FT-1"] == c["FT-2"] == "PASS" and c["DC-9"] == "PASS", c
    claims = en["revision_history"]["latest_entry_claims"]
    assert len(claims) == 3 and claims[0]["sections_cited"] == ["5.2"], claims
    assert checks(en)["RH-6"] == "PASS", en["checks"]

    # planted document-control defects
    bad = tmp / "bad"
    bad.mkdir(exist_ok=True)
    f1 = bad / "UM-9999 - EXAMPLE RUO PANEL USERS MANUAL draft Rev 3.docx"
    build(f1, 3, header_rev=4)
    run(HERE / "extract_doc.py", f1, "--out", tmp / "x_bad")
    cb = checks(json.loads((tmp / "x_bad" / "extract.json").read_text()))
    assert cb["DC-3"] == "FAIL", cb            # USERS MANUAL draft / USER MANUAL
    assert cb["DC-4"] == "FAIL", cb            # file name Rev 3, header Rev 4
    assert cb["DC-5"] == "FAIL", cb            # "draft"
    assert cb["RH-2"] == "FAIL", cb            # header Rev 4, history latest Rev 3

    # --- step 7 scans (candidates)
    s = en["scans"]
    ids = {h["id"] for h in s["regulatory_watchlist"]}
    assert {"QMSR-SECTIONS", "ISO13485-OLD"} <= ids, ids
    assert any(not r["has_full_statement"] for r in s["ruo_statements"]), s["ruo_statements"]
    assert any("diagnose" in c["term"].lower() for c in s["claims_language"]), s["claims_language"]
    assert any(c["cites"].endswith("8.4") for c in s["cross_references"]), s["cross_references"]
    assert any({c["a"]["value"], c["b"]["value"]} == {"24", "96"} for c in s["conflict_candidates"]), s["conflict_candidates"]

    # --- step 5 and 6: which file is newer, and the revision history against the differences
    print(run(HERE / "compare_revisions.py", tmp / "x_new" / "extract.json", tmp / "x_old" / "extract.json",
              "--out", tmp / "cmp"))                       # given newest first on purpose
    d = json.loads((tmp / "cmp" / "diff.json").read_text())
    assert d["old"]["revision"] == "2" and d["new"]["revision"] == "3", (d["old"], d["new"])
    assert "page header" in d["order_basis"], d["order_basis"]
    by_id = {c["id"]: c for c in d["changes"]}
    unlisted = [by_id[i] for i in d["changed_not_listed"]]
    assert any("20 ng" in (c["new"] or {}).get("text", "") for c in unlisted), unlisted      # 10 ng -> 20 ng
    assert not any("45 minutes" in (c["new"] or {}).get("text", "") for c in unlisted), unlisted
    assert any("-20" in t for t in d["listed_not_found"]), d["listed_not_found"]             # storage not changed
    assert not any("incubation" in t for t in d["listed_not_found"]), d["listed_not_found"]
    assert not d["history_carryover"], d["history_carryover"]
    out = run(HERE / "compare_revisions.py", tmp / "x_new" / "extract.json", tmp / "x_bad" / "extract.json",
              "--out", tmp / "cmp2")
    assert "Rev 3" in out and "Rev 4" in out
    out = run(HERE / "compare_revisions.py", tmp / "x_new" / "extract.json", tmp / "x_new" / "extract.json",
              "--out", tmp / "cmp3", ok=False)
    assert "cannot be told" in out, out

    # --- step 6 and 7: the annotated copy
    findings = {
        "document": "UM-9999 Rev 3",
        "reviewed_on": "2026-12-18",
        "revision_history": [
            {"kind": "missing", "text": "Section 4.1: DNA input changed from 10 ng to 20 ng per reaction."},
            {"kind": "incorrect", "text": "The entry says Section 6.1 storage was updated to -20 °C; Section 6.1 still reads 2-8 °C."}],
        "document_control": [],
        "recommendations": [
            {"type": "conflict", "section": "§2.0 / §7.0", "text": "§2.0 says 24 reactions, §7.0 says 96 reactions.",
             "update": "State one kit size in both sections."},
            {"type": "regulation", "section": "§9.0", "text": "ISO 13485:2003 is superseded.", "update": "Cite ISO 13485:2016."}]}
    fj = tmp / "findings.json"
    fj.write_text(json.dumps(findings), encoding="utf-8")
    before = sha(new)
    print(run(HERE / "annotate_review.py", new, fj, "--out-dir", tmp / "annotated"))
    assert sha(new) == before, "the source file was changed"
    out = tmp / "annotated" / f"{TITLE} - Claude review.docx"
    assert out.exists(), list((tmp / "annotated").iterdir())
    doc = docx.Document(out)
    hist = doc.tables[-1]
    cell = hist.rows[3].cells[1]

    def colour(run):
        return str(run.font.color.rgb) if run.font.color is not None and run.font.color.rgb is not None else None
    red = [p for p in cell.paragraphs if any(colour(r) == "FF0000" for r in p.runs)]
    assert len(red) == 2 and red[0].text.startswith("Missing from this entry: Section 4.1"), [p.text for p in cell.paragraphs]
    assert red[1].text.startswith("Incorrect in this entry:"), red[1].text
    for p in red:                               # same font as the entry
        assert p.runs[0].font.name == "Calibri" and p.runs[0].font.size == Pt(9), (p.runs[0].font.name, p.runs[0].font.size)
    assert cell.paragraphs[0].runs[0].font.color.rgb is None       # the entry itself is untouched
    assert not any(colour(r) == "FF0000" for row in hist.rows[:3] for c in row.cells for p in c.paragraphs for r in p.runs)
    tail = [p for p in doc.paragraphs if any(colour(r) == "E36C0A" for r in p.runs)]
    texts = [p.text for p in tail]
    assert texts[0] == "Claude Recommendation" and "Claude recommendation" in texts[1], texts
    assert any(t.startswith("1. [Conflict between sections] §2.0 / §7.0:") for t in texts), texts
    assert any(t.startswith("2. [Regulatory requirement] §9.0:") and "Required update: Cite ISO 13485:2016." in t for t in texts), texts
    body_children = [c for c in doc.element.body if c.tag in (qn("w:p"), qn("w:tbl"))]
    assert body_children[-1].tag == qn("w:p") and "Cite ISO 13485:2016" in "".join(body_children[-1].itertext()), "recommendations are not last"
    assert body_children.index(hist._tbl) < body_children.index(tail[0]._p), "the block is not below the document content"

    # a PDF source gets a notes file
    pdf_dir = tmp / "pdf"
    pdf_dir.mkdir(exist_ok=True)
    conv = subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(pdf_dir), str(old)],
                          capture_output=True, text=True)
    pdf = pdf_dir / f"{TITLE}.pdf"
    if conv.returncode == 0 and pdf.exists():
        print(run(HERE / "extract_doc.py", pdf, "--out", tmp / "x_pdf"))
        ep = json.loads((tmp / "x_pdf" / "extract.json").read_text())
        assert ep["identity"]["document_id"] == "UM-9999" and ep["identity"]["revision"] == "2", ep["identity"]
        assert ep["revision_history"] and ep["revision_history"]["latest_revision"] == "2", ep["revision_history"]
        assert "FAIL" not in checks(ep).values(), ep["checks"]
        print(run(HERE / "annotate_review.py", pdf, fj, "--out-dir", tmp / "annotated"))
        assert (tmp / "annotated" / f"{TITLE} - Claude review notes.docx").exists()
    else:
        print("(LibreOffice not available: PDF path not exercised)")
    print(f"selftest OK ({tmp})")


if __name__ == "__main__":
    main()
