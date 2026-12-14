#!/usr/bin/env python3
"""Extract a Pillar SOP / WI (.docx) into a reviewable outline.

    python3 extract_sop.py <file.docx> --out <dir>

Writes:
  <dir>/extract.json  document control data (file name, every header and footer part,
                      revision history table) and every body block with its id
  <dir>/outline.md    the body as text, one block per line, each with its block id
                      (b0, b1, ...). Quote these ids in findings and in the change plan.

Block ids are positions in the document body. They are only valid for the file they
were extracted from: after apply_sop_updates.py has written a new file, extract again.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import docx

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sopdocx as sx  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402


def parse_file_name(path):
    stem = Path(path).stem
    doc_id = sx.DOC_ID_RE.search(stem.replace("_", " "))
    rev = re.search(r"(?i)\brev(?:ision)?[\s._-]*([A-Za-z]{1,2}|\d{1,3})\b", stem)
    return {"file_name": Path(path).name,
            "document_id": doc_id.group(1) if doc_id else None,
            "revision": rev.group(1) if rev else None}


def header_footer(doc):
    out = []
    for kind, name, part in sx.header_footer_parts(doc):
        paras = sx.part_paragraphs(part)
        lines = [sx.para_text(p).strip() for p in paras]
        lines = [l for l in lines if l]
        text = "\n".join(lines)
        fields = sorted({c for p in paras for c in sx.field_codes(p)})
        doc_ids = sorted(set(sx.DOC_ID_RE.findall(text)))
        revs = [m.group(2) for m in sx.REV_RE.finditer(text)]
        out.append({"kind": kind, "part": name, "text": text, "document_ids": doc_ids,
                    "revisions": revs, "field_codes": fields})
    return out


def heading_level(doc, p_el):
    ppr = p_el.find(qn("w:pPr"))
    if ppr is None:
        return None, None, False
    style = ppr.find(qn("w:pStyle"))
    sid = style.get(qn("w:val")) if style is not None else None
    name = None
    if sid:
        try:
            name = doc.styles.element.xpath(f'w:style[@w:styleId="{sid}"]/w:name/@w:val')[0]
        except IndexError:
            name = sid
    m = re.match(r"(?i)heading\s*(\d)", name or "")
    lvl = int(m.group(1)) if m else None
    numbered = ppr.find(qn("w:numPr")) is not None
    return name, lvl, numbered


def body(doc):
    blocks, counters = [], [0] * 9
    for i, el in enumerate(sx.body_blocks(doc)):
        kind = sx.block_kind(el)
        b = {"id": f"b{i}", "kind": kind}
        if kind == "paragraph":
            text = sx.para_text(el)
            name, lvl, numbered = heading_level(doc, el)
            b.update(text=text, style=name)
            if lvl:
                b["heading_level"] = lvl
                if not re.match(r"^\s*\d", text):
                    counters[lvl - 1] += 1
                    for k in range(lvl, 9):
                        counters[k] = 0
                    b["inferred_number"] = ".".join(str(n) for n in counters[:lvl])
            elif numbered:
                b["auto_numbered"] = True
            if el.find(".//" + qn("w:drawing")) is not None or el.find(".//" + qn("w:pict")) is not None:
                b["has_image"] = True
            if el.find(".//" + sx.W_INS) is not None or el.find(".//" + sx.W_DEL) is not None:
                b["has_tracked_changes"] = True
        elif kind == "table":
            b["rows"] = sx.table_matrix(el)
        else:
            b["text"] = "\n".join(sx.para_text(p) for p in el.iter(sx.W_P)).strip()
        blocks.append(b)
    return blocks


def revision_history(doc, blocks):
    found = sx.find_revision_history(doc)
    if not found:
        return None
    idx, hrow, cols = found
    rows = blocks[idx]["rows"]
    data = [r for r in rows[hrow + 1:]]
    entries = []
    for r in data:
        e = {k: (r[c] if c < len(r) else "") for k, c in cols.items()}
        e["empty"] = not any(x.strip() for x in r)
        entries.append(e)
    filled = [e for e in entries if not e["empty"] and e.get("revision", "").strip()]
    latest = max(filled, key=lambda e: sx.rev_sort_key(e["revision"])) if filled else None
    order = None
    if len(filled) >= 2:
        order = ("newest_first" if sx.rev_sort_key(filled[0]["revision"]) > sx.rev_sort_key(filled[-1]["revision"])
                 else "oldest_first")
    return {"block": f"b{idx}", "header_row": hrow, "columns": cols,
            "header_cells": rows[hrow], "entries": entries,
            "latest_revision": latest["revision"].strip() if latest else None,
            "order": order, "has_empty_row": any(e["empty"] for e in entries)}


def auto_checks(name, hf, hist):
    """Mechanical document-control comparisons. PASS / FAIL / REVIEW with what was seen."""
    checks = []
    headers = [h for h in hf if h["kind"] == "header" and h["text"]]
    h_ids = sorted({i for h in headers for i in h["document_ids"]})
    h_revs = sorted({r for h in headers for r in h["revisions"]})

    def add(check, result, seen):
        checks.append({"check": check, "result": result, "seen": seen})

    if not headers:
        add("header present", "FAIL", "no header text in any header part")
    if name["document_id"] and h_ids:
        add("file name id = header id", "PASS" if h_ids == [name["document_id"]] else "FAIL",
            f"file name {name['document_id']}, header {h_ids}")
    else:
        add("file name id = header id", "REVIEW", f"file name {name['document_id']}, header {h_ids}")
    if len(h_revs) > 1:
        add("header revision same in every header part", "FAIL", f"header revisions {h_revs}")
    if name["revision"] and h_revs:
        add("file name revision = header revision",
            "PASS" if h_revs == [name["revision"]] else "FAIL",
            f"file name {name['revision']}, header {h_revs}")
    if hist is None:
        add("revision history table found", "REVIEW", "no table with revision and description columns")
    elif h_revs:
        add("header revision = latest revision history entry",
            "PASS" if h_revs == [hist["latest_revision"]] else "FAIL",
            f"header {h_revs}, history latest {hist['latest_revision']}")
    else:
        add("header revision = latest revision history entry", "REVIEW",
            f"no revision readable in header text; history latest {hist['latest_revision']}")
    codes = sorted({c for h in headers for c in h["field_codes"]
                    if not re.match(r"(?i)\s*(PAGE|NUMPAGES|SECTIONPAGES)\b", c)})
    if codes:
        add("header fields", "REVIEW", "header holds field codes " + "; ".join(codes)
            + " - a revision held in a field or document property is not changed by a text edit")
    return checks


def outline(blocks, limit=400):
    lines = []
    for b in blocks:
        if b["kind"] == "paragraph":
            t = b["text"].strip()
            if not t and not b.get("has_image"):
                continue
            tag = ""
            if b.get("heading_level"):
                num = f" (number inferred: {b['inferred_number']})" if b.get("inferred_number") else ""
                tag = f" H{b['heading_level']}{num}"
            elif b.get("auto_numbered"):
                tag = " list"
            if b.get("has_image"):
                tag += " image"
            if b.get("has_tracked_changes"):
                tag += " TRACKED-CHANGES"
            lines.append(f"[{b['id']}{tag}] {t}")
        elif b["kind"] == "table":
            lines.append(f"[{b['id']} table, {len(b['rows'])} rows]")
            for r, row in enumerate(b["rows"]):
                cells = " | ".join(c.replace("\n", " / ") for c in row)
                lines.append(f"    r{r}: {cells}")
        else:
            lines.append(f"[{b['id']} content control - not editable by the script] {b['text'][:limit]}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("docx")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if not a.docx.lower().endswith(".docx"):
        sys.exit("Only .docx is supported. Read a PDF with the Read tool; a .doc must be saved as .docx first.")
    doc = docx.Document(a.docx)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    name = parse_file_name(a.docx)
    hf = header_footer(doc)
    blocks = body(doc)
    hist = revision_history(doc, blocks)
    data = {"source": str(Path(a.docx).resolve()), "file_name": name, "headers_and_footers": hf,
            "revision_history": hist, "auto_checks": auto_checks(name, hf, hist), "blocks": blocks}
    (out / "extract.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "outline.md").write_text(outline(blocks), encoding="utf-8")
    print(f"{len(blocks)} body blocks -> {out/'outline.md'}")
    print(f"file name: {name}")
    for h in hf:
        print(f"{h['kind']} {h['part']}: {h['text'][:120]!r}")
    print("revision history:", {k: hist[k] for k in ('block', 'columns', 'latest_revision', 'order')} if hist else None)
    for c in data["auto_checks"]:
        print(f"  {c['result']:6} {c['check']}: {c['seen']}")


if __name__ == "__main__":
    main()
