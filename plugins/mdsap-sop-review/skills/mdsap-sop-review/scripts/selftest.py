#!/usr/bin/env python3
"""End-to-end check of extract_sop.py and apply_sop_updates.py on a made-up SOP.

    python3 selftest.py [--keep <dir>]

The sample is fictional (SOP-9999); it is not a Pillar document.
"""
import argparse
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

HERE = Path(__file__).resolve().parent


def build_sample(path):
    d = docx.Document()
    sec = d.sections[0]
    sec.different_first_page_header_footer = True
    for hdr in (sec.header, sec.first_page_header):
        t = hdr.add_table(1, 3, width=docx.shared.Inches(6))
        t.rows[0].cells[0].text = "Example Co."
        t.rows[0].cells[1].text = "SOP-9999 - Complaint Handling"
        p = t.rows[0].cells[2].paragraphs[0]
        p.add_run("Rev. ")          # revision split over two runs, as Word often does
        p.add_run("4").bold = True
    sec.footer.paragraphs[0].text = "Confidential - SOP-9999 Rev. 4"
    d.add_heading("Purpose", 1)
    d.add_paragraph("This procedure describes how complaints are received and handled.")
    d.add_heading("Procedure", 1)
    d.add_paragraph("Complaints are logged by Customer Support within 5 business days.")
    p = d.add_paragraph()
    p.add_run("Each complaint is evaluated to decide whether an ")
    p.add_run("investigation").italic = True
    p.add_run(" is needed.")
    d.add_paragraph("Obsolete step that is to be removed.")
    t = d.add_table(2, 2)
    t.rows[0].cells[0].text, t.rows[0].cells[1].text = "Role", "Responsibility"
    t.rows[1].cells[0].text, t.rows[1].cells[1].text = "QA", "Reviews complaints"
    d.add_heading("Revision History", 1)
    h = d.add_table(3, 3)
    for c, v in enumerate(["Revision", "Description of Change", "Effective Date"]):
        h.rows[0].cells[c].text = v
    for r, row in enumerate([["3", "Updated roles", "2024-01-10"], ["4", "Added logging time", "2025-03-02"]], 1):
        for c, v in enumerate(row):
            h.rows[r].cells[c].text = v
    d.save(path)


def run(*args, ok=True):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)
    if (r.returncode == 0) != ok:
        sys.exit(f"FAILED: {' '.join(map(str, args))}\n{r.stdout}\n{r.stderr}")
    return r.stdout + r.stderr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep")
    a = ap.parse_args()
    tmp = Path(a.keep) if a.keep else Path(tempfile.mkdtemp())
    tmp.mkdir(parents=True, exist_ok=True)
    src = tmp / "SOP-9999 Complaint Handling Rev 4.docx"
    build_sample(src)
    print(run(HERE / "extract_sop.py", src, "--out", tmp / "x"))
    ex = json.loads((tmp / "x" / "extract.json").read_text())
    assert ex["file_name"] == {"file_name": src.name, "document_id": "SOP-9999", "revision": "4"}, ex["file_name"]
    assert ex["revision_history"]["latest_revision"] == "4"
    assert all(c["result"] == "PASS" for c in ex["auto_checks"]), ex["auto_checks"]
    by_text = {b.get("text"): b["id"] for b in ex["blocks"] if b["kind"] == "paragraph"}
    b_log = by_text["Complaints are logged by Customer Support within 5 business days."]
    b_eval = next(i for t, i in by_text.items() if t and t.startswith("Each complaint is evaluated"))
    b_old = by_text["Obsolete step that is to be removed."]
    b_roles = next(b["id"] for b in ex["blocks"] if b["kind"] == "table" and b["rows"][0][0] == "Role")

    plan = {
        "source_revision": "4", "new_revision": "5",
        "approval": {"approved_by": "Test Reviewer, QA", "date": "2026-12-14", "findings_approved": ["G-01", "G-02"]},
        "revision_history": {"values": {"revision": "5", "description": "Added reportability evaluation (G-01, G-02).",
                                        "date": "TBD"}},
        "edits": [
            {"finding": "G-01", "op": "replace_text", "block": b_eval,
             "find": "whether an investigation is needed", "replace": "whether an investigation is needed and whether it is reportable"},
            {"finding": "G-01", "op": "insert_after", "block": b_eval,
             "paragraphs": ["Each complaint is evaluated for adverse event reporting.", "The decision is recorded."]},
            {"finding": "G-02", "op": "replace_paragraph", "block": b_log, "expect": "Complaints are logged",
             "text": "Complaints are logged by Customer Support within 2 business days."},
            {"finding": "G-02", "op": "delete", "block": b_old, "expect": "Obsolete step"},
            {"finding": "G-02", "op": "set_cell", "block": b_roles, "row": 1, "col": 1, "expect": "Reviews",
             "text": "Reviews complaints and decides reportability"},
            {"finding": "G-02", "op": "add_row", "block": b_roles, "values": ["RA", "Submits reports"]},
        ],
    }
    pj = tmp / "changes.json"

    # 1. no approval -> refused
    bad = dict(plan, approval={})
    pj.write_text(json.dumps(bad))
    assert "NOTHING WRITTEN" in run(HERE / "apply_sop_updates.py", src, pj, "--out-dir", tmp / "o", ok=False)
    # 2. edit for a finding that was not approved -> refused
    bad = json.loads(json.dumps(plan)); bad["approval"]["findings_approved"] = ["G-01"]
    pj.write_text(json.dumps(bad))
    assert "did not approve" in run(HERE / "apply_sop_updates.py", src, pj, "--out-dir", tmp / "o", ok=False)
    # 3. stale block text -> refused
    bad = json.loads(json.dumps(plan)); bad["edits"][3]["expect"] = "Something else"
    pj.write_text(json.dumps(bad))
    assert "expected text" in run(HERE / "apply_sop_updates.py", src, pj, "--out-dir", tmp / "o", ok=False)
    assert not (tmp / "o").exists(), "a refused plan must write nothing"
    # 4. approved plan
    pj.write_text(json.dumps(plan, indent=1))
    out = run(HERE / "apply_sop_updates.py", src, pj, "--out-dir", tmp / "o")
    print(out)
    assert out.count("VERIFIED") == 2, out

    clean = tmp / "o" / "SOP-9999 Complaint Handling Rev 5_clean.docx"
    red = tmp / "o" / "SOP-9999 Complaint Handling Rev 5_redline.docx"
    run(HERE / "extract_sop.py", clean, "--out", tmp / "c")
    cx = json.loads((tmp / "c" / "extract.json").read_text())
    texts = [b.get("text") for b in cx["blocks"] if b["kind"] == "paragraph"]
    assert "Complaints are logged by Customer Support within 2 business days." in texts
    assert "Each complaint is evaluated to decide whether an investigation is needed and whether it is reportable." in texts
    i = texts.index("Each complaint is evaluated for adverse event reporting.")
    assert texts[i + 1] == "The decision is recorded."
    assert "Obsolete step that is to be removed." not in texts
    roles = next(b["rows"] for b in cx["blocks"] if b["kind"] == "table" and b["rows"][0][0] == "Role")
    assert roles == [["Role", "Responsibility"], ["QA", "Reviews complaints and decides reportability"], ["RA", "Submits reports"]], roles
    assert cx["revision_history"]["entries"][-1]["revision"] == "5"
    assert cx["revision_history"]["entries"][-1]["date"] == "TBD"
    assert all(c["result"] == "PASS" for c in cx["auto_checks"]), cx["auto_checks"]
    for h in cx["headers_and_footers"]:
        assert "Rev. 5" in h["text"] and "Rev. 4" not in h["text"], h
    # the italic run inside the replaced text keeps the paragraph intact
    # redline: visible text equals the clean text, and the marks are there
    run(HERE / "extract_sop.py", red, "--out", tmp / "r")
    rx = json.loads((tmp / "r" / "extract.json").read_text())
    rtexts = [b.get("text") for b in rx["blocks"] if b["kind"] == "paragraph" and b.get("text")]
    assert [t for t in texts if t] == rtexts, "redline (accepted view) differs from clean"
    with zipfile.ZipFile(red) as z:
        body = z.read("word/document.xml").decode()
        assert body.count("<w:ins ") >= 8 and body.count("<w:del ") >= 4 and "w:delText" in body
        hdr = "".join(z.read(n).decode() for n in z.namelist() if n.startswith("word/header"))
        assert "<w:ins " in hdr and "<w:del " in hdr
    # the source is untouched
    assert docx.Document(src).sections[0].footer.paragraphs[0].text.endswith("Rev. 4")
    print("SELFTEST PASSED")


if __name__ == "__main__":
    main()
