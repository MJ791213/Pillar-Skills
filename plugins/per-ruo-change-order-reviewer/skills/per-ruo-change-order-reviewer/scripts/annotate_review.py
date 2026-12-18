#!/usr/bin/env python3
"""Write the review findings into a copy of the document, in colour.

    python3 annotate_review.py <source file> <findings.json> --out-dir <dir> [--revision <rev>]

The source file is never changed. For a .docx the script writes
"<file name> - Claude review.docx":

  RED     in the revision history table, in the Description cell of the latest entry (or the
          entry given with --revision), in the cell's own font: every statement that is
          missing from the entry or incorrect in it.
  ORANGE  at the bottom of the document, in the body font, under the heading
          "Claude Recommendation": every required update found in the content (conflicts
          between sections, regulatory requirements that are out of date or not met, other), with a note that these
          are Claude's recommendations and not part of the controlled document.
  RED     at the bottom as well, under "Document control findings": file name, header and
          revision number mismatches, which have no place in the revision history table.

For a .pdf or .xlsx the findings cannot be written into the file in its own font: the script
writes "<file name> - Claude review notes.docx" with the same content and says so.

findings.json:
  {
    "document": "UM-0200 Rev 3",                       (optional, for the note)
    "reviewed_on": "2026-12-18",                       (optional, default today)
    "revision_history": [
      {"kind": "missing",   "text": "§5.3: incubation time changed from 30 min to 45 min."},
      {"kind": "incorrect", "text": "Entry says §6.1 storage was changed to -20 °C; §6.1 reads 2-8 °C."}
    ],
    "document_control": ["File name title \"...\" differs from the header title \"...\"."],
    "recommendations": [
      {"type": "conflict",   "section": "§4.2 / §7.1", "text": "...", "update": "..."},
      {"type": "regulation", "section": "§2.0",        "text": "...", "update": "..."},
      {"type": "other",      "section": "§8.0",        "text": "...", "update": "..."}
    ]
  }
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import perdocx as px  # noqa: E402

RH_LABEL = {"missing": "Missing from this entry: ", "incorrect": "Incorrect in this entry: "}
REC_LABEL = {"conflict": "Conflict between sections", "regulation": "Regulatory requirement",
             "other": "Other required update"}
HEADING = "Claude Recommendation"
NOTE = ("Note: this section was added by Claude during the document review{doc}{on}. Everything in it is a "
        "Claude recommendation and is not part of the controlled content of this document. The document owner "
        "decides on each item. Remove this section, and the red text in the revision history table, before "
        "the document is released.")


def load_findings(path):
    f = json.loads(Path(path).read_text(encoding="utf-8"))
    rh = []
    for item in f.get("revision_history", []):
        if isinstance(item, str):
            item = {"kind": "incorrect", "text": item}
        if item.get("kind") not in RH_LABEL:
            sys.exit(f"revision_history item kind must be 'missing' or 'incorrect': {item}")
        if not item.get("text", "").strip():
            sys.exit(f"revision_history item has no text: {item}")
        rh.append(item)
    recs = []
    for item in f.get("recommendations", []):
        if isinstance(item, str):
            item = {"type": "other", "text": item}
        if item.get("type", "other") not in REC_LABEL:
            sys.exit(f"recommendation type must be one of {sorted(REC_LABEL)}: {item}")
        if not item.get("text", "").strip():
            sys.exit(f"recommendation has no text: {item}")
        recs.append(item)
    dc = [d if isinstance(d, str) else d.get("text", "") for d in f.get("document_control", [])]
    return {"document": f.get("document"), "reviewed_on": f.get("reviewed_on") or date.today().isoformat(),
            "revision_history": rh, "recommendations": recs, "document_control": [d for d in dc if d.strip()]}


def rec_text(n, r):
    sec = f" {r['section']}:" if r.get("section") else ""
    upd = f" Required update: {r['update'].strip()}" if r.get("update", "").strip() else ""
    return f"{n}. [{REC_LABEL[r.get('type', 'other')]}]{sec} {r['text'].strip()}{upd}"


def note_text(f):
    doc = f" of {f['document']}" if f.get("document") else ""
    return NOTE.format(doc=doc, on=f" on {f['reviewed_on']}")


# ------------------------------------------------------------------ .docx

def body_model(doc):
    """A plain body paragraph to take the font from: the last one that is ordinary text."""
    from docx.oxml.ns import qn
    best = None
    for el in doc.element.body:
        if el.tag != px.W_P:
            continue
        text = px.para_text(el).strip()
        ppr = el.find(qn("w:pPr"))
        style = ""
        if ppr is not None and ppr.find(qn("w:pStyle")) is not None:
            style = ppr.find(qn("w:pStyle")).get(qn("w:val")) or ""
        if len(text) < 20 or any(k in style.lower() for k in ("heading", "title", "toc", "caption")):
            continue
        best = el
    return best


def annotate_docx(src, f, out, revision=None):
    import docx
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    doc = docx.Document(src)
    blocks = px.body_blocks(doc)
    report = {"red_in_revision_history": 0, "red_at_bottom": 0, "orange_at_bottom": 0, "row": None}

    # --- red, in the revision history table
    rh_left = list(f["revision_history"])
    found = px.find_revision_history(blocks)
    if found and rh_left:
        idx, hrow, cols = found
        tbl = blocks[idx]
        rows = tbl.findall(px.W_TR)
        target = px.latest_history_row(tbl, hrow, cols, revision)
        if target is not None:
            cells = rows[target].findall(px.W_TC)
            if cols["description"] < len(cells):
                tc = cells[cols["description"]]
                paras = tc.findall(px.W_P)
                model = next((p for p in reversed(paras) if px.para_text(p).strip()), paras[-1] if paras else None)
                ppr = px.clone_ppr(model, keep_numbering=False)
                rpr = px.first_rpr(tc)
                anchor = paras[-1] if paras else None
                for item in rh_left:
                    p = px.new_paragraph(RH_LABEL[item["kind"]] + item["text"].strip(), ppr, rpr, color=px.RED)
                    if anchor is None:
                        tc.append(p)
                    else:
                        anchor.addnext(p)
                    anchor = p
                    report["red_in_revision_history"] += 1
                report["row"] = px.cell_text(cells[cols["revision"]])
                rh_left = []

    # --- the block at the bottom
    model = body_model(doc)
    ppr = px.clone_ppr(model) if model is not None else None
    rpr = px.first_rpr(model) if model is not None else None
    new = [OxmlElement("w:p")]
    new.append(px.new_paragraph(HEADING, ppr, rpr, color=px.ORANGE, bold=True))
    new.append(px.new_paragraph(note_text(f), ppr, rpr, color=px.ORANGE, italic=True))
    if rh_left:
        new.append(px.new_paragraph("Revision history findings (no revision history table was found to write them in)",
                                    ppr, rpr, color=px.RED, bold=True))
        for item in rh_left:
            new.append(px.new_paragraph(RH_LABEL[item["kind"]].replace("this entry", "the revision history") + item["text"].strip(),
                                        ppr, rpr, color=px.RED))
            report["red_at_bottom"] += 1
    if f["document_control"]:
        new.append(px.new_paragraph("Document control findings (file name, header and revision number)",
                                    ppr, rpr, color=px.RED, bold=True))
        for n, text in enumerate(f["document_control"], 1):
            new.append(px.new_paragraph(f"{n}. {text.strip()}", ppr, rpr, color=px.RED))
            report["red_at_bottom"] += 1
    new.append(px.new_paragraph("Required updates to the content", ppr, rpr, color=px.ORANGE, bold=True))
    if f["recommendations"]:
        for n, r in enumerate(f["recommendations"], 1):
            new.append(px.new_paragraph(rec_text(n, r), ppr, rpr, color=px.ORANGE))
            report["orange_at_bottom"] += 1
    else:
        new.append(px.new_paragraph("None: no conflict between sections and no out-of-date regulatory requirement "
                                    "was found in this revision.", ppr, rpr, color=px.ORANGE))
    body = doc.element.body
    sect = body.find(qn("w:sectPr"))
    for p in new:
        if sect is not None:
            sect.addprevious(p)
        else:
            body.append(p)
    doc.save(out)
    return report


# ------------------------------------------------------------------ other formats

def notes_docx(src, f, out):
    import docx
    from docx.shared import RGBColor
    red, orange = RGBColor.from_string(px.RED), RGBColor.from_string(px.ORANGE)
    doc = docx.Document()

    def line(text, color, bold=False, italic=False):
        run = doc.add_paragraph().add_run(text)
        run.font.color.rgb, run.bold, run.italic = color, bold, italic
    name, _ = px.clean_file_name(src)
    doc.add_paragraph().add_run(f"Review notes for {name}").bold = True
    doc.add_paragraph(f"The source is a {Path(src).suffix.lower()} file, so the findings could not be written into "
                      "the document in its own font. Supply the .docx to get an annotated copy.")
    if f["revision_history"]:
        line("Revision history findings", red, bold=True)
        for item in f["revision_history"]:
            line(RH_LABEL[item["kind"]].replace("this entry", "the latest entry") + item["text"].strip(), red)
    if f["document_control"]:
        line("Document control findings (file name, header and revision number)", red, bold=True)
        for n, text in enumerate(f["document_control"], 1):
            line(f"{n}. {text.strip()}", red)
    line(HEADING, orange, bold=True)
    line(note_text(f), orange, italic=True)
    if f["recommendations"]:
        for n, r in enumerate(f["recommendations"], 1):
            line(rec_text(n, r), orange)
    else:
        line("None: no conflict between sections and no out-of-date regulatory requirement was found in this revision.", orange)
    doc.save(out)
    return {"red_in_revision_history": 0, "red_at_bottom": len(f["revision_history"]) + len(f["document_control"]),
            "orange_at_bottom": len(f["recommendations"]), "row": None}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source")
    ap.add_argument("findings")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--revision", help="write the red text in this revision's entry (default: the latest entry)")
    ap.add_argument("--name", help="the real file name, when the upload renamed the file")
    a = ap.parse_args()
    src = Path(a.source)
    f = load_findings(a.findings)
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    real, _ = px.clean_file_name(a.name or src)
    stem = Path(real).stem
    if src.suffix.lower() == ".docx":
        out = out_dir / f"{stem} - Claude review.docx"
        if out.resolve() == src.resolve():
            sys.exit("The output would overwrite the source file. Choose another --out-dir.")
        rep = annotate_docx(src, f, out, a.revision)
    elif src.suffix.lower() in (".pdf", ".xlsx", ".xlsm"):
        out = out_dir / f"{stem} - Claude review notes.docx"
        rep = notes_docx(src, f, out)
    else:
        sys.exit("Only .docx, .pdf and .xlsx sources are supported.")
    print(f"wrote {out}")
    print(f"  red, in the revision history table: {rep['red_in_revision_history']}"
          + (f" (entry: Rev {rep['row']})" if rep["row"] else ""))
    print(f"  red, at the bottom: {rep['red_at_bottom']}")
    print(f"  orange, at the bottom: {rep['orange_at_bottom']}")
    if f["revision_history"] and src.suffix.lower() == ".docx" and not rep["red_in_revision_history"]:
        print("  NOTE: no revision history entry was found to write in; the red findings are at the bottom.")


if __name__ == "__main__":
    main()
