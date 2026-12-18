#!/usr/bin/env python3
"""Extract one document of a PER (RUO Change Order) and run the document-control checks.

    python3 extract_doc.py <file> --out <dir> [--name "<real file name>"] [--today YYYY-MM-DD]

<file> is a .docx (full support), .pdf or .xlsx (text only: header and footer checks
come back as REVIEW and are read by eye).

Writes:
  <dir>/extract.json  file name, every header and footer part, eQMS properties, the
                      revision history table, the document-control checks (PASS / FAIL /
                      REVIEW / N/A, each with the evidence read), every body block with
                      its section, and the content scans (candidates, not findings)
  <dir>/outline.md    the body as text, one block per line with its id and section

The source file is only read.
"""
import argparse
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import perdocx as px  # noqa: E402

ASSETS = Path(__file__).resolve().parent.parent / "assets"
DRAFT_MARKERS = re.compile(r"(?i)\b(draft|copy|final|redline|tracked|track changes|clean|old|new|edits?|wip|"
                           r"v\d+)\b|\(\d+\)")
PAGE_RE = re.compile(r"(?i)\bpage\s*\d*\s*(?:of|/)\s*\d*")
REV_PIECE_RE = re.compile(px.REV_PATTERN + r"|\b(?i:rev(?:ision)?)\b\.?\s*:?\s*$")
STOP = set("the a an and or of to in on at for with by is are was be been as that this these those from it "
           "its into than then not no if per each all any must shall should may can will within after before "
           "during using use used until when where which who whose".split())


# ------------------------------------------------------------------ file name

def file_name_info(path, real_name=None):
    uploaded = Path(path).name
    name, stem = px.clean_file_name(real_name or path)
    ids = px.doc_ids_in(stem)
    rev = re.search(r"[\s._-]+(?:(?i:rev(?:ision)?)[\s._-]*(\d{1,3}(?:\.\d{1,2})?|[A-Z]{1,2})"
                    r"|(?i:r|v)(\d{1,3}(?:\.\d{1,2})?))\s*$", stem)
    title_stem = stem[:rev.start()].strip() if rev else stem
    markers = sorted({m.group(0).lower() for m in DRAFT_MARKERS.finditer(title_stem)})
    return {"uploaded_as": uploaded, "real_name": name, "stem": stem, "title": title_stem,
            "document_ids": ids, "document_id": ids[0] if ids else None,
            "revision": (rev.group(1) or rev.group(2)) if rev else None, "draft_markers": markers}


# ------------------------------------------------------------------ header / footer

def title_from_lines(lines):
    """The header line that names the document: the one with the document id, else the longest."""
    cands = []
    for line in lines:
        t = px.squash(PAGE_RE.sub(" ", REV_PIECE_RE.sub(" ", line)))
        t = t.strip(" -|\u2013\u2014:")
        if len(px.norm_title(t)) < 3:
            continue
        cands.append((bool(px.doc_ids_in(t)), len(t), t))
    if not cands:
        return None
    cands.sort(reverse=True)
    return cands[0][2]


def summarise_part(kind, name, lines, codes=()):
    text = "\n".join(lines)
    return {"kind": kind, "part": name, "text": text, "lines": lines,
            "document_ids": px.doc_ids_in(text), "revisions": px.revisions_in(text),
            "title": title_from_lines(lines) if kind == "header" else None,
            "field_codes": sorted(set(codes))}


def header_summary(parts):
    headers = [p for p in parts if p["kind"] == "header" and p["text"].strip()]
    footers = [p for p in parts if p["kind"] == "footer" and p["text"].strip()]
    ids = sorted({i for h in headers for i in h["document_ids"]})
    revs = sorted({r for h in headers for r in h["revisions"]}, key=px.rev_sort_key)
    titles = []
    for h in headers:
        if h["title"] and h["title"] not in titles:
            titles.append(h["title"])
    return {"document_ids": ids, "document_id": ids[0] if len(ids) == 1 else None,
            "revisions": revs, "revision": revs[0] if len(revs) == 1 else None,
            "titles": titles, "title": titles[0] if len(titles) == 1 else None,
            "footer_text": "\n".join(f["text"] for f in footers), "header_parts": len(headers)}


# ------------------------------------------------------------------ .docx

def read_docx(path):
    import docx
    from docx.oxml.ns import qn
    doc = docx.Document(path)
    parts = []
    for kind, name, part in px.header_footer_parts(doc):
        lines = [px.squash(px.para_text(p)) for p in part.element.iter(px.W_P)]
        parts.append(summarise_part(kind, name, [l for l in lines if l], px.field_codes(part.element)))

    style_names = {}
    for s in doc.styles.element.findall(qn("w:style")):
        n = s.find(qn("w:name"))
        style_names[s.get(qn("w:styleId"))] = n.get(qn("w:val")) if n is not None else s.get(qn("w:styleId"))

    els = px.body_blocks(doc)
    blocks = []
    for i, el in enumerate(els):
        b = {"id": f"b{i}"}
        if el.tag == px.W_P:
            ppr = el.find(qn("w:pPr"))
            sid = None
            if ppr is not None and ppr.find(qn("w:pStyle")) is not None:
                sid = ppr.find(qn("w:pStyle")).get(qn("w:val"))
            style = style_names.get(sid, sid)
            b.update(kind="paragraph", text=px.para_text(el).strip(), style=style)
            m = re.match(r"(?i)heading\s*(\d)", style or "")
            if m:
                b["heading_level"] = int(m.group(1))
            if ppr is not None and ppr.find(qn("w:numPr")) is not None:
                b["auto_numbered"] = True
            if el.find(".//" + qn("w:drawing")) is not None or el.find(".//" + qn("w:pict")) is not None:
                b["has_image"] = True
        else:
            b.update(kind="table", rows=px.table_matrix(el))
        if el.find(".//" + px.W_INS) is not None or el.find(".//" + px.W_DEL) is not None:
            b["has_tracked_changes"] = True
        blocks.append(b)

    hist = None
    found = px.find_revision_history(els)
    if found:
        idx, hrow, cols = found
        hist = {"block": f"b{idx}", "header_row": hrow, "columns": cols, "rows": blocks[idx]["rows"]}
        blocks[idx]["is_revision_history"] = True

    comments = 0
    for rel in doc.part.rels.values():
        if rel.reltype.endswith("/comments") and not rel.is_external:
            comments = len(rel.target_part.element.findall(qn("w:comment"))) if hasattr(rel.target_part, "element") \
                else rel.target_part.blob.count(b"<w:comment ")
    tracked = sum(1 for _ in doc.element.body.iter(px.W_INS, px.W_DEL))
    return {"format": "docx", "parts": parts, "blocks": blocks, "history": hist,
            "custom_properties": px.custom_properties(doc),
            "core_title": doc.core_properties.title or None,
            "tracked_changes": tracked, "comments": comments, "warnings": []}


# ------------------------------------------------------------------ .pdf

def pdf_pages(path):
    try:
        out = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, check=True)
        pages = out.stdout.split("\f")
    except (OSError, subprocess.CalledProcessError):
        import pypdf
        pages = [(pg.extract_text() or "") for pg in pypdf.PdfReader(str(path)).pages]
    return [p for p in pages if p.strip()]


def read_pdf(path):
    pages = pdf_pages(path)
    warnings = ["PDF: the header, footer and tables were rebuilt from page text. Read the pages yourself "
                "before reporting any header, footer or revision history result. A source .docx gives "
                "exact results and is needed for an annotated copy in the document's own font."]

    def key(line):
        return re.sub(r"\d+", "#", px.squash(line))
    top, bottom = Counter(), Counter()
    page_lines = []
    for pg in pages:
        lines = [l for l in pg.splitlines() if l.strip()]
        page_lines.append(lines)
        top.update({key(l) for l in lines[:6]})
        bottom.update({key(l) for l in lines[-4:]})
    need = max(2, int(len(pages) * 0.6 + 0.999)) if len(pages) > 1 else 99
    head_keys = {k for k, n in top.items() if n >= need}
    foot_keys = {k for k, n in bottom.items() if n >= need}
    head_lines, foot_lines, body_lines = [], [], []
    for n, lines in enumerate(page_lines):
        for j, l in enumerate(lines):
            k = key(l)
            if j < 6 and k in head_keys:
                if n == len(page_lines) - 1:
                    head_lines.append(l)
            elif j >= len(lines) - 4 and k in foot_keys:
                if n == len(page_lines) - 1:
                    foot_lines.append(px.squash(l))
            else:
                body_lines.append(l)
        body_lines.append("")
    if len(pages) == 1:
        head_lines = page_lines[0][:4]
        body_lines = page_lines[0][4:]
        warnings.append("One page only: the first four lines were taken as the page header.")
    head_split = []
    for l in head_lines:                     # header cells sit side by side on one line
        head_split += [c for c in re.split(r"\s{3,}|\t", l) if c.strip()]
    parts = [summarise_part("header", "page header (from text)", head_split),
             summarise_part("footer", "page footer (from text)", foot_lines)]
    blocks, buf = [], []

    def flush():
        if buf:
            blocks.append({"id": f"b{len(blocks)}", "kind": "paragraph", "text": px.squash(" ".join(buf)),
                           "style": None})
            buf.clear()
    hist_rows, in_hist = [], False
    for l in body_lines:
        s = px.squash(l)
        if not s:
            flush()
            continue
        if re.match(r"(?i)^(?:\d+(?:\.\d+)*\.?\s+)?(revision|change|document) history\b", s):
            flush()
            in_hist = True
            blocks.append({"id": f"b{len(blocks)}", "kind": "paragraph", "text": s, "style": None})
            continue
        if in_hist:
            cells = [c.strip() for c in re.split(r"\s{2,}|\t", l.strip()) if c.strip()]
            if re.match(r"^\d+(?:\.\d+)*\.?\s+[A-Z]", s) and not re.fullmatch(r"\d{1,3}(?:\.\d{1,2})?|[A-Z]{1,2}", cells[0]):
                in_hist = False
            else:
                hist_rows.append(cells)
                continue
        m = re.match(r"^(\d+(?:\.\d+)*)\.?\s+(\S.*)$", s)
        if m or re.match(r"^[\u2022\-\*o]\s", s):
            flush()
        buf.append(s)
        if m and len(s) <= 80 and not s.endswith((".", ";", ",", ":")) and plain_heading(m.group(1), m.group(2)):
            flush()                           # a heading line stands alone
    flush()
    hist = None
    if hist_rows:
        head = next((i for i, r in enumerate(hist_rows[:3])
                     if {"revision", "description"} <= set(px.classify_history_columns(r))), None)
        if head is not None:
            cols = px.classify_history_columns(hist_rows[head])
            rows, width = [hist_rows[head]], len(hist_rows[head])
            for r in hist_rows[head + 1:]:
                if re.fullmatch(r"\d{1,3}(?:\.\d{1,2})?|[A-Z]{1,2}", r[0]):
                    rows.append((r + [""] * width)[:max(width, len(r))])
                elif len(rows) > 1:                      # wrapped line of the description
                    c = cols["description"]
                    if c < len(rows[-1]):
                        rows[-1][c] = (rows[-1][c] + " " + " ".join(r)).strip()
            hist = {"block": None, "header_row": 0, "columns": cols, "rows": rows}
        blocks.append({"id": f"b{len(blocks)}", "kind": "table", "rows": hist_rows, "is_revision_history": True})
    return {"format": "pdf", "parts": parts, "blocks": blocks, "history": hist, "custom_properties": {},
            "core_title": None, "tracked_changes": 0, "comments": 0, "warnings": warnings, "pages": len(pages)}


# ------------------------------------------------------------------ .xlsx

def read_xlsx(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True)
    parts, blocks, hist = [], [], None
    for ws in wb.worksheets:
        for kind, hf in (("header", ws.oddHeader), ("footer", ws.oddFooter)):
            lines = [px.squash(re.sub(r"&[A-Z]|&\"[^\"]*\"|&\d+", " ", getattr(hf, side).text or ""))
                     for side in ("left", "center", "right")]
            lines = [l for l in lines if l]
            if lines:
                parts.append(summarise_part(kind, f"{ws.title} {kind}", lines))
        rows = [["" if v is None else str(v) for v in row] for row in ws.iter_rows(values_only=True)]
        rows = [r for r in rows if any(c.strip() for c in r)]
        if not rows:
            continue
        blocks.append({"id": f"b{len(blocks)}", "kind": "paragraph", "text": f"Sheet: {ws.title}",
                       "style": "Heading 1", "heading_level": 1})
        b = {"id": f"b{len(blocks)}", "kind": "table", "rows": rows}
        for r, row in enumerate(rows[:30]):
            cols = px.classify_history_columns(row)
            if "revision" in cols and "description" in cols:
                hist = {"block": b["id"], "header_row": 0, "columns": cols, "rows": rows[r:]}
                b["is_revision_history"] = True
        blocks.append(b)
    warnings = ["Excel: the print header and footer of each sheet were read; a title block typed into the "
                "cells is in the body. Confirm the header by eye. An annotated copy is written as a "
                "separate notes file, not into the workbook."]
    return {"format": "xlsx", "parts": parts, "blocks": blocks, "history": hist, "custom_properties": {},
            "core_title": wb.properties.title, "tracked_changes": 0, "comments": 0, "warnings": warnings}


# ------------------------------------------------------------------ sections

def number_sections(blocks):
    """Give every block the section it sits in. Returns (sections, numbering source)."""
    sections, counters, current = [], [0] * 9, {"number": None, "title": None}
    explicit = inferred = 0
    for b in blocks:
        if b["kind"] == "paragraph" and b.get("text"):
            text = b["text"]
            m = re.match(r"^(\d+(?:\.\d+){0,4})\.?[\s\t]+(\S.*)$", text)
            lvl = b.get("heading_level")
            is_toc = (b.get("style") or "").lower().startswith("toc") or re.search(r"\t\d+$", text)
            short = len(text) <= 120 and not text.rstrip().endswith((".", ";", ","))
            if is_toc:
                b["toc"] = True
            elif m and (lvl or (short and not b.get("auto_numbered") and plain_heading(m.group(1), m.group(2)))):
                number, title = m.group(1), m.group(2).strip()
                current = {"number": number, "title": title}
                sections.append({"number": number, "title": title, "block": b["id"], "source": "explicit"})
                b["is_heading"] = True
                explicit += 1
                nums = [int(x) for x in number.split(".")]
                for k, v in enumerate(nums[:9]):
                    counters[k] = v
                for k in range(len(nums), 9):
                    counters[k] = 0
            elif lvl:
                counters[lvl - 1] += 1
                for k in range(lvl, 9):
                    counters[k] = 0
                number = ".".join(str(n) for n in counters[:lvl] if n) or None
                current = {"number": number, "title": text}
                sections.append({"number": number, "title": text, "block": b["id"], "source": "inferred"})
                b["is_heading"] = True
                inferred += 1
        b["section"] = current["number"]
        b["section_title"] = current["title"]
    source = "explicit" if explicit and not inferred else "inferred" if inferred else "none"
    return sections, source


def plain_heading(number, title):
    """A numbered line with no heading style: a heading, or a typed step of a procedure?"""
    if not title[:1].isupper():
        return False
    words = title.split()
    if "." in number:
        return True                      # 5.2 Title, 5.2.1 Step text: both are citable places
    letters = [c for c in title if c.isalpha()]
    all_caps = bool(letters) and sum(c.isupper() for c in letters) / len(letters) > 0.8
    return all_caps or (len(words) <= 5 and all(w[:1].isupper() or len(w) <= 3 for w in words))


def section_exists(number, sections):
    """True when the number is a heading here; 'step' when only a heading above it is."""
    nums = {s["number"] for s in sections if s["number"]}
    variants = {number, re.sub(r"\.0$", "", number), number + ".0"}
    if nums & variants:
        return True
    parts = number.split(".")
    for k in range(len(parts) - 1, 0, -1):
        parent = ".".join(parts[:k])
        if {parent, parent + ".0"} & nums:
            return "step"
    return False


# ------------------------------------------------------------------ revision history

def parse_date(text):
    t = px.squash(text)
    for fmt in ("%Y-%m-%d", "%d %b %Y", "%d %B %Y", "%d%b%Y", "%b %d, %Y", "%B %d, %Y", "%d-%b-%Y",
                "%d-%b-%y", "%Y/%m/%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(t.title() if "%b" in fmt or "%B" in fmt else t, fmt).date()
        except ValueError:
            pass
    return None


def split_claims(description):
    pieces = []
    for line in re.split(r"[\n\r;\u2022\u25cf\u25aa]+|(?:^|\s)[-\u2013]\s+(?=[A-Z])", description or ""):
        for s in re.split(r"(?<=[A-Za-z0-9\)\]%])\.\s+(?=[A-Z\u00a7])", line):
            s = px.squash(s).strip(" .-\u2013")
            s = re.sub(r"^\(?\d{1,2}[\.\)]\s+", "", s)
            if len(s) >= 4:
                pieces.append(s)
    return pieces


def revision_history(hist, sections):
    if not hist:
        return None
    cols, rows, hrow = hist["columns"], hist["rows"], hist["header_row"]
    entries = []
    for r in rows[hrow + 1:]:
        e = {k: (r[c].strip() if c < len(r) else "") for k, c in cols.items()}
        e["empty"] = not any(x.strip() for x in r)
        m = re.search(r"(\d{1,3}(?:\.\d{1,2})?|\b[A-Z]{1,2}\b)", e.get("revision", ""))
        e["revision_value"] = m.group(1) if m else None
        entries.append(e)
    filled = [e for e in entries if not e["empty"] and e["revision_value"]]
    latest = max(filled, key=lambda e: px.rev_sort_key(e["revision_value"])) if filled else None
    order = None
    if len(filled) >= 2:
        order = ("newest_first" if px.rev_sort_key(filled[0]["revision_value"]) >
                 px.rev_sort_key(filled[-1]["revision_value"]) else "oldest_first")
    claims = []
    if latest:
        for c in split_claims(latest.get("description", "")):
            cited = section_refs(c)
            claims.append({"text": c, "sections_cited": cited,
                           "sections_exist": {s: section_exists(s, sections) for s in cited},
                           "vague": bool(re.fullmatch(r"(?i)(general |minor |various |misc\w* )?(updates?|changes?|"
                                                      r"revisions?|edits?|corrections?|updated|revised)( made)?"
                                                      r"( per (dcr|co|per)[- ]?\d+)?\.?", c))})
    return {"block": hist["block"], "columns": cols, "header_cells": rows[hrow], "entries": entries,
            "latest_revision": latest["revision_value"] if latest else None, "latest_entry": latest,
            "latest_entry_claims": claims, "order": order}


def section_refs(text):
    out = []
    for m in px.SECTION_REF_RE.finditer(text or ""):
        if m.group(1) not in out:
            out.append(m.group(1))
    return out


# ------------------------------------------------------------------ checks

def run_checks(fn, hs, parts, props, rh, sections, data, conventions, today):
    checks = []

    def add(cid, check, result, evidence):
        checks.append({"id": cid, "check": check, "result": result, "evidence": evidence})

    headers = [p for p in parts if p["kind"] == "header" and p["text"].strip()]
    soft = data["format"] != "docx"          # rebuilt from text: never a hard FAIL on a mismatch

    def bad():
        return "REVIEW" if soft else "FAIL"

    # --- step 2: file title against the header
    if not headers:
        add("DC-1", "Page header present", bad(), "no header text found in any header part")
    else:
        add("DC-1", "Page header present", "PASS", f"{len(headers)} header part(s) with text")
    h_ids = hs["document_ids"]
    if fn["document_id"] and h_ids:
        same = [px.norm_doc_id(fn["document_id"])] == h_ids and len(fn["document_ids"]) == 1
        add("DC-2", "File name document id = header document id", "PASS" if same else bad(),
            f"file name: {', '.join(fn['document_ids'])}; header: {', '.join(h_ids)}")
    else:
        add("DC-2", "File name document id = header document id", "REVIEW",
            f"file name: {fn['document_id'] or 'no id read'}; header: {', '.join(h_ids) or 'no id read'}")
    if hs["titles"]:
        ht = hs["titles"][0]
        if fn["title"] == ht:
            res, note = "PASS", "identical"
        elif px.norm_title(fn["title"]) == px.norm_title(ht):
            res, note = "REVIEW", "same words, different capitals, spacing or punctuation"
        else:
            res, note = bad(), "the words differ"
        add("DC-3", "File name title = header title", res,
            f"file name: \"{fn['title']}\"; header: \"{ht}\" ({note})")
    else:
        add("DC-3", "File name title = header title", "REVIEW",
            f"file name: \"{fn['title']}\"; no title line read in the header")
    if fn["revision"] is None:
        add("DC-4", "File name revision = header revision", "N/A",
            "the file name carries no revision (Pillar's convention)")
    elif hs["revisions"]:
        ok = [px.rev_major(r) for r in hs["revisions"]] == [px.rev_major(fn["revision"])]
        add("DC-4", "File name revision = header revision", "REVIEW" if ok else bad(),
            f"file name: Rev {fn['revision']}; header: Rev {', '.join(hs['revisions'])}"
            + (" (they agree; confirm the name the file is published under carries no revision)" if ok else ""))
    else:
        add("DC-4", "File name revision = header revision", "REVIEW",
            f"file name: Rev {fn['revision']}; no revision read in the header")
    header_words = set(px.norm_title(" ".join(hs["titles"])).split())
    markers = [m for m in fn["draft_markers"] if not set(px.norm_title(m).split()) <= header_words or not header_words]
    if markers:
        add("DC-5", "No draft markers in the file name", "FAIL" if hs["titles"] else "REVIEW",
            "file name contains: " + ", ".join(markers) + " (not part of the header title)")
    else:
        add("DC-5", "No draft markers in the file name", "PASS", fn["real_name"])
    if len(headers) > 1:
        problems = []
        if len(hs["document_ids"]) > 1:
            problems.append("ids " + ", ".join(hs["document_ids"]))
        if len(hs["revisions"]) > 1:
            problems.append("revisions " + ", ".join(hs["revisions"]))
        if len({px.norm_title(t) for t in hs["titles"]}) > 1:
            problems.append("titles " + " / ".join(f'"{t}"' for t in hs["titles"]))
        add("DC-6", "Every header part shows the same id, title and revision",
            "FAIL" if problems else "PASS", "; ".join(problems) or "all header parts agree")
    elif len(hs["revisions"]) > 1:
        add("DC-6", "Every header part shows the same id, title and revision", "FAIL",
            "revisions in one header: " + ", ".join(hs["revisions"]))
    title_prop = props.get("##TITLE##")
    if title_prop and hs["titles"]:
        same = px.norm_title(title_prop) == px.norm_title(hs["titles"][0])
        add("DC-7", "Header title = eQMS title property (##TITLE##)", "PASS" if same else "FAIL",
            f"header: \"{hs['titles'][0]}\"; ##TITLE##: \"{title_prop}\"")
    rev_prop = props.get("##REVISION##")
    if rev_prop and hs["revisions"]:
        try:
            delta = float(px.rev_major(hs["revisions"][0])) - float(px.rev_major(rev_prop))
            res = "PASS" if delta in (0, 1) else "FAIL" if delta < 0 else "REVIEW"
        except ValueError:
            res = "REVIEW"
        add("DC-8", "Header revision against the eQMS revision property (##REVISION##)", res,
            f"header: Rev {hs['revisions'][0]}; ##REVISION## (last published): {rev_prop}")

    # --- step 3: header revision against the revision history
    if rh is None:
        add("RH-1", "Revision history table present", "REVIEW" if soft else "FAIL",
            "no table with a revision column and a description column was found")
    else:
        add("RH-1", "Revision history table present", "PASS",
            f"columns: {' | '.join(px.squash(c) for c in rh['header_cells'])}; "
            f"{sum(1 for e in rh['entries'] if not e['empty'])} entries")
        latest = rh["latest_revision"]
        if hs["revisions"] and latest:
            exact = hs["revisions"] == [latest]
            major = {px.rev_major(r) for r in hs["revisions"]} == {px.rev_major(latest)}
            res = "PASS" if (exact or major) and len(hs["revisions"]) == 1 else bad()
            note = "" if exact or not major else " (major revisions agree; the header carries the major revision only)"
            add("RH-2", "Header revision = latest revision history entry", res,
                f"header: Rev {', '.join(hs['revisions'])}; revision history latest: Rev {latest}{note}")
        else:
            add("RH-2", "Header revision = latest revision history entry", "REVIEW",
                f"header: {', '.join(hs['revisions']) or 'no revision read'}; "
                f"revision history latest: {latest or 'none read'}")
        filled = [e for e in rh["entries"] if not e["empty"]]
        vals = [e["revision_value"] for e in filled if e["revision_value"]]
        dup = sorted({v for v in vals if vals.count(v) > 1})
        keys = [px.rev_sort_key(v) for v in vals]
        in_order = keys == sorted(keys) or keys == sorted(keys, reverse=True)
        gaps = []
        nums = sorted({int(float(v)) for v in vals if re.fullmatch(r"\d+(\.\d+)?", v)})
        if nums:
            gaps = [n for n in range(nums[0], nums[-1]) if n not in nums]
        if dup or not in_order:
            add("RH-3", "Revisions in sequence", "FAIL",
                ("listed twice: " + ", ".join(dup) + "; " if dup else "") + ("" if in_order else "rows are not in revision order: " + ", ".join(vals)))
        elif gaps:
            add("RH-3", "Revisions in sequence", "REVIEW", f"revisions {', '.join(vals)}: no entry for {', '.join(map(str, gaps))}")
        else:
            add("RH-3", "Revisions in sequence", "PASS", ", ".join(vals))
        blanks = []
        for e in filled:
            for k in rh["columns"]:
                if k != "change_order" and not e.get(k, "").strip():
                    blanks.append(f"Rev {e['revision_value'] or '?'}: {k} blank")
        le = rh["latest_entry"] or {}
        ph = [f"{k}: \"{le[k]}\"" for k in rh["columns"] if px.PLACEHOLDER_RE.search(le.get(k, ""))
              and not (k == "description" and len(le[k]) > 40)]
        if blanks or ph:
            add("RH-4", "Entries complete, latest entry free of placeholders", "FAIL",
                "; ".join(blanks + ["latest entry " + p for p in ph]))
        else:
            add("RH-4", "Entries complete, latest entry free of placeholders", "PASS", "no blank cell, no Draft / TBD / Pending")
        if "date" in rh["columns"]:
            dated = [(e["revision_value"], e.get("date", ""), parse_date(e.get("date", ""))) for e in filled]
            unread = [f"Rev {r}: \"{d}\"" for r, d, p in dated if d and p is None]
            ordered = sorted([x for x in dated if x[2] and x[0]], key=lambda x: px.rev_sort_key(x[0]))
            bad_order = [f"Rev {b[0]} ({b[1]}) is dated before Rev {a[0]} ({a[1]})"
                         for a, b in zip(ordered, ordered[1:]) if b[2] < a[2]]
            future = [f"Rev {r} ({d}) is after {today.isoformat()}" for r, d, p in dated if p and p > today]
            if bad_order:
                add("RH-5", "Dates in revision order", "FAIL", "; ".join(bad_order))
            elif future or unread:
                add("RH-5", "Dates in revision order", "REVIEW",
                    "; ".join(future + (["not read as a date: " + ", ".join(unread)] if unread else []))
                    + (" (a draft may carry its planned date: confirm)" if future else ""))
            else:
                add("RH-5", "Dates in revision order", "PASS", "; ".join(f"Rev {r}: {d}" for r, d, _ in dated))
        claims = rh["latest_entry_claims"]
        missing = sorted({s for c in claims for s, ok in c["sections_exist"].items() if ok is False})
        steps = sorted({s for c in claims for s, ok in c["sections_exist"].items() if ok == "step"})
        vague = [c["text"] for c in claims if c["vague"]]
        if not claims:
            add("RH-6", "Latest entry says what changed", "FAIL", "the latest entry has no description")
        elif missing and data["numbering"] == "explicit":
            add("RH-6", "Sections the latest entry cites exist", "FAIL",
                "cited by the latest entry but not a section of this revision: " + ", ".join(missing))
        elif missing or vague or steps:
            add("RH-6", "Latest entry can be checked against the content", "REVIEW",
                ("cited sections not matched to a heading: " + ", ".join(missing) + ". " if missing else "")
                + ("cited as a numbered step under an existing heading, open and confirm: " + ", ".join(steps) + ". " if steps else "")
                + ("too vague to check: " + "; ".join(f'"{v}"' for v in vague) if vague else ""))
        else:
            add("RH-6", "Latest entry can be checked against the content", "PASS",
                f"{len(claims)} listed update(s); every cited section exists")

    # --- leftovers
    if data["tracked_changes"] or data["comments"]:
        add("DC-9", "No tracked changes or comments left in the file", "FAIL",
            f"{data['tracked_changes']} tracked change mark(s), {data['comments']} comment(s)")
    elif data["format"] == "docx":
        add("DC-9", "No tracked changes or comments left in the file", "PASS", "none")
    if conventions and data["format"] == "docx":
        footer = px.norm_title(hs["footer_text"])
        want = px.norm_title(conventions["footer"]["controlled_copy_statement"])
        tpl = conventions["footer"]["template"]
        if not footer:
            add("FT-1", "Footer present", "FAIL", "no footer text in any footer part")
        else:
            add("FT-1", "Footer controlled-copy statement", "PASS" if want in footer else "REVIEW",
                f"expected \"{conventions['footer']['controlled_copy_statement']}\"; footer: \"{px.squash(hs['footer_text'])[:160]}\"")
            m = re.search(r"(?i)form[- ]?(\d{4})\s*rev\.?\s*(\d+)", hs["footer_text"])
            known = {px.norm_doc_id(t["id"]): t["revision"] for t in [tpl] + conventions["footer"].get("other_templates", [])}
            if not m:
                add("FT-2", "Footer template reference", "REVIEW", "no 'Doc. Template Form-xxxx Rev. n' read in the footer")
            else:
                tid, trev = f"FORM-{m.group(1)}", m.group(2)
                if tid in known:
                    add("FT-2", "Footer template reference", "PASS" if known[tid] == trev else "REVIEW",
                        f"footer: {tid} Rev. {trev}; conventions file: Rev. {known[tid]}"
                        + ("" if known[tid] == trev else " (ask whether the template was revised before reporting an error)"))
                else:
                    add("FT-2", "Footer template reference", "REVIEW", f"footer: {tid} Rev. {trev}: a template the conventions file does not list")
    return checks


# ------------------------------------------------------------------ content scans

UNIT_FAMILIES = [
    ("temperature", r"°\s?[CF]|\bdegrees? ?[CF]?\b"),
    ("volume", r"[µμu]L\b|\bmL\b|\bL\b"),
    ("mass", r"\b[npf]g\b|[µμu]g\b|\bmg\b|\bkg\b"),
    ("concentration", r"\b[npf]M\b|[µμu]M\b|\bmM\b|ng/[µμu]L|\bU/[µμu]L"),
    ("percent", r"%"),
    ("time", r"\bsec(?:ond)?s?\b|\bmin(?:ute)?s?\b|\bh(?:ou)?rs?\b|\bdays?\b|\bweeks?\b|\bmonths?\b|\byears?\b"),
    ("speed", r"\brpm\b|\bx ?g\b|\brcf\b"),
    ("count", r"\bcycles?\b|\bbp\b|\bcopies\b|\breads?\b|\bsamples?\b|\breactions?\b|\brxns?\b|\btests?\b|\blibraries\b"),
]
NUM = r"(?<![\w.])[-\u2212+\u00b1\u2264\u2265<>~]?\s?\d+(?:[.,]\d+)?(?:\s?(?:-|\u2013|to|\u00b1)\s?[-\u2212]?\d+(?:\.\d+)?)?"
QTY_RE = re.compile(rf"({NUM})\s?({'|'.join('(?:' + u + ')' for _, u in UNIT_FAMILIES)})")
CITE_RE = re.compile(
    r"(?:\bEN\s)?\bISO(?:/IEC)?(?:/T[RS])?\s?\d{4,5}(?:-\d+)*(?:\s?:\s?\d{4})?(?:\s?[+/]\s?A(?:MD|md|md\.)?\s?\d+(?:\s?:\s?\d{4})?)?"
    r"|\bIEC(?:/T[RS])?\s?\d{5}(?:-\d+)*(?:\s?:\s?\d{4})?(?:\s?[+/]\s?A(?:MD|md)?\s?\d+(?:\s?:\s?\d{4})?)?"
    r"|\b\d{1,2}\s?CFR\s?(?:Parts?\s?)?\d+(?:\.\d+)?(?:\([a-z0-9]+\))*"
    r"|\bCLSI\s[A-Z]{1,3}\d{1,3}[A-Za-z]?(?:-[A-Z]?\d?)?(?:\s?(?:\d(?:st|nd|rd|th)\s[Ee]d\w*|Ed\.?\s?\d))?"
    r"|\b(?:Regulation\s)?\(E[UC]\)\s?(?:No\.?\s?)?\d{2,4}/\d{2,4}|\b\d{2}/\d{2,3}/E(?:E)?C\b"
    r"|\bMDCG\s\d{4}-\d+|\bMEDDEV\s[\d./]+")


def iter_text(blocks):
    """(block id, section, text) for every paragraph and table row outside the revision history."""
    for b in blocks:
        if b.get("is_revision_history") or b.get("toc"):
            continue
        if b["kind"] == "paragraph":
            if b.get("text"):
                yield b["id"], b.get("section"), b["text"]
        else:
            for r, row in enumerate(b["rows"]):
                t = " | ".join(px.squash(c) for c in row if c.strip())
                if t:
                    yield f"{b['id']}.r{r}", b.get("section"), t


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.;:!?])\s+(?=[A-Z(])|\s\|\s|\n", text) if s.strip()]


def stems(text):
    return {w[:4] for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in STOP}


def scan(blocks, sections, own_ids, watch, numbering):
    out = {"regulatory_watchlist": [], "citations": [], "ruo_statements": [], "claims_language": [],
           "cross_references": [], "referenced_documents": [], "quantities": [], "conflict_candidates": [],
           "placeholders": []}
    cites, refdocs, quantities = defaultdict(list), defaultdict(list), []
    ruo_seen = False
    claims_re = re.compile(watch["ruo"]["claims_language"])
    for bid, sec, text in iter_text(blocks):
        where = {"block": bid, "section": sec}
        for e in watch["entries"]:
            for m in re.finditer(e["pattern"], text):
                out["regulatory_watchlist"].append({**where, "id": e["id"], "cited": m.group(0),
                                                    "quote": px.squash(text)[:300], "issue": e["issue"],
                                                    "recommend": e["recommend"], "confidence": e["confidence"]})
        for m in CITE_RE.finditer(text):
            cites[px.squash(m.group(0))].append(bid)
        for s in sentences(text):
            low = s.lower()
            if "research use only" in low or re.search(r"\bRUO\b", s):
                ruo_seen = True
                if "research use only" in low:
                    full = "not for use in diagnostic procedures" in px.squash(text).lower()
                    out["ruo_statements"].append({**where, "quote": px.squash(s)[:240],
                                                  "has_full_statement": full})
            stripped = re.sub(r"(?i)not for use in diagnostic procedures\.?", " ", s)
            m = claims_re.search(stripped)
            if m:
                out["claims_language"].append({**where, "term": m.group(0), "quote": px.squash(s)[:240]})
            for m in px.PLACEHOLDER_RE.finditer(s):
                if m.group(1).lower() != "draft" or len(s) < 60:
                    out["placeholders"].append({**where, "term": m.group(0), "quote": px.squash(s)[:200]})
            for m in QTY_RE.finditer(s):
                unit = m.group(2)
                fam = next(f for f, u in UNIT_FAMILIES if re.fullmatch(u, unit))
                value = re.sub(r"\s+", "", m.group(1)).replace("\u2212", "-").replace("\u2013", "-")
                quantities.append({**where, "value": value, "unit": unit, "family": fam,
                                   "quote": px.squash(s)[:240], "_stems": stems(QTY_RE.sub(" ", s))})
        for m in px.SECTION_REF_RE.finditer(text):
            if not sections or re.match(r"(?i)step", m.group(0)) or section_exists(m.group(1), sections):
                continue
            near = text[max(0, m.start() - 60):m.end() + 20]
            if re.search(r"(?i)\b(ISO|IEC|CFR|CLSI|IVDR|MDR|EP\d\d|annex|article)\b", near):
                continue                      # a clause of a standard, not of this document
            out["cross_references"].append({**where, "cites": m.group(0), "quote": px.squash(near),
                                            "numbering": numbering})
        for did in px.doc_ids_in(text):
            if did in own_ids:
                continue
            m = re.search("(?i:" + "[- ]?".join(re.escape(x) for x in did.split("-")) + ")"
                          + r"[^.;\n]{0,40}?" + px.REV_PATTERN, text)
            refdocs[did].append({"block": bid, "section": sec, "revision": m.group(1) if m else None,
                                 "quote": px.squash(text)[:160]})
    for c, where in sorted(cites.items()):
        out["citations"].append({"citation": c, "blocks": sorted(set(where))[:8], "count": len(where)})
    by_std = defaultdict(set)
    for c in cites:
        m = re.match(r"((?:EN\s)?(?:ISO|IEC)[/A-Z]*\s?\d{4,5}(?:-\d+)*)\s?:\s?(\d{4})", c)
        if m:
            by_std[re.sub(r"\s+", " ", m.group(1))].add(m.group(2))
    out["editions_disagree"] = [{"standard": k, "editions": sorted(v)} for k, v in by_std.items() if len(v) > 1]
    for did, uses in sorted(refdocs.items()):
        revs = sorted({u["revision"] for u in uses if u["revision"]})
        out["referenced_documents"].append({"document_id": did, "mentions": len(uses), "revisions_cited": revs,
                                            "revisions_disagree": len(revs) > 1,
                                            "first": uses[0]})
    cands = []
    for i, a in enumerate(quantities):
        for b in quantities[i + 1:]:
            if a["family"] != b["family"] or a["block"] == b["block"]:
                continue
            if a["value"] == b["value"] and a["unit"].lower() == b["unit"].lower():
                continue
            shared = a["_stems"] & b["_stems"]
            if len(shared) >= 2:
                cands.append((len(shared), {"family": a["family"], "shared_words": sorted(shared),
                                            "a": {k: a[k] for k in ("block", "section", "value", "unit", "quote")},
                                            "b": {k: b[k] for k in ("block", "section", "value", "unit", "quote")}}))
    cands.sort(key=lambda x: -x[0])
    out["conflict_candidates"] = [c for _, c in cands[:60]]
    for q in quantities:
        q.pop("_stems")
    out["quantities"] = quantities[:600]
    out["ruo_document"] = ruo_seen
    return out


# ------------------------------------------------------------------ outline

def outline(blocks):
    lines = []
    for b in blocks:
        sec = f" §{b['section']}" if b.get("section") else ""
        if b["kind"] == "paragraph":
            if not b.get("text") and not b.get("has_image"):
                continue
            tag = " HEADING" if b.get("is_heading") else " toc" if b.get("toc") else ""
            tag += " image" if b.get("has_image") else ""
            tag += " TRACKED-CHANGES" if b.get("has_tracked_changes") else ""
            lines.append(f"[{b['id']}{sec}{tag}] {b.get('text', '')}")
        else:
            tag = " REVISION-HISTORY" if b.get("is_revision_history") else ""
            lines.append(f"[{b['id']}{sec} table, {len(b['rows'])} rows{tag}]")
            for r, row in enumerate(b["rows"]):
                lines.append(f"    r{r}: " + " | ".join(c.replace("\n", " / ") for c in row))
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ main

def extract(path, real_name=None, today=None, use_conventions=True):
    path = Path(path)
    ext = path.suffix.lower()
    if ext == ".docx":
        data = read_docx(path)
    elif ext == ".pdf":
        data = read_pdf(path)
    elif ext in (".xlsx", ".xlsm"):
        data = read_xlsx(path)
    else:
        sys.exit(f"{ext or 'this file type'} is not supported. Use .docx (best), .pdf or .xlsx; "
                 "save a .doc as .docx first.")
    today = today or date.today()
    fn = file_name_info(path, real_name)
    hs = header_summary(data["parts"])
    sections, numbering = number_sections(data["blocks"])
    data["numbering"] = numbering
    rh = revision_history(data["history"], sections)
    conventions = json.loads((ASSETS / "pillar-conventions.json").read_text()) if use_conventions else None
    watch = json.loads((ASSETS / "regulatory-watchlist.json").read_text())
    checks = run_checks(fn, hs, data["parts"], data["custom_properties"], rh, sections, data, conventions, today)
    own = set(hs["document_ids"]) | set(fn["document_ids"])
    return {"schema": "per-doc-extract/1", "source": str(path.resolve()), "format": data["format"],
            "file_name": fn, "header": hs, "header_footer_parts": data["parts"],
            "custom_properties": data["custom_properties"], "core_title": data["core_title"],
            "identity": {"document_id": hs["document_id"] or fn["document_id"],
                         "title": hs["title"] or fn["title"],
                         "revision": hs["revision"] or (rh or {}).get("latest_revision") or fn["revision"],
                         "revision_source": "header" if hs["revision"] else "revision history" if rh and rh.get("latest_revision")
                         else "file name" if fn["revision"] else None},
            "revision_history": rh, "checks": checks, "heading_number_source": numbering,
            "sections": sections, "blocks": data["blocks"],
            "scans": scan(data["blocks"], sections, own, watch, numbering),
            "tracked_changes": data["tracked_changes"], "comments": data["comments"],
            "warnings": data["warnings"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--name", help="the real file name, when the upload renamed the file")
    ap.add_argument("--today", help="review date, YYYY-MM-DD (default: today)")
    ap.add_argument("--no-conventions", action="store_true", help="skip Pillar's footer and template checks")
    a = ap.parse_args()
    today = date.fromisoformat(a.today) if a.today else None
    ex = extract(a.file, a.name, today, not a.no_conventions)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "extract.json").write_text(json.dumps(ex, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "outline.md").write_text(outline(ex["blocks"]), encoding="utf-8")
    idn = ex["identity"]
    print(f"{idn['document_id'] or '?'} | {idn['title'] or '?'} | Rev {idn['revision'] or '?'} "
          f"(revision from {idn['revision_source']}) -> {out / 'extract.json'}")
    for c in ex["checks"]:
        print(f"  {c['result']:6} {c['id']:5} {c['check']}: {c['evidence']}")
    s = ex["scans"]
    print(f"  scans: {len(s['regulatory_watchlist'])} watchlist hit(s), {len(s['citations'])} citation(s), "
          f"{len(s['conflict_candidates'])} conflict candidate(s), {len(s['cross_references'])} broken "
          f"cross-reference candidate(s), {len(s['claims_language'])} claims-language hit(s), "
          f"{len(s['ruo_statements'])} RUO statement(s)")
    for w in ex["warnings"]:
        print("  WARNING:", w)


if __name__ == "__main__":
    main()
