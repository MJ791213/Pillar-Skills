"""Shared .docx helpers for the MDSAP SOP review scripts (python-docx + lxml)."""
import copy
import re
from datetime import datetime, timezone

from docx.oxml import OxmlElement
from docx.oxml.ns import qn

W_P, W_TBL, W_SDT, W_R, W_T = (qn(f"w:{t}") for t in ("p", "tbl", "sdt", "r", "t"))
W_TR, W_TC, W_DEL, W_INS = (qn(f"w:{t}") for t in ("tr", "tc", "del", "ins"))
HEADER_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/header"
FOOTER_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer"

DOC_ID_RE = re.compile(r"\b((?:[A-Z]{2,5}|Form)-\d+(?:\.\d+)*(?:-\d+)?)\b")
REV_RE = re.compile(r"\b(Rev(?:ision)?\.?\s*(?:No\.?|Number|#)?\s*:?\s*)([A-Za-z]{1,2}|\d{1,3}(?:\.\d+)?)\b")


# ---------------------------------------------------------------- reading

def para_text(p):
    """Visible text of a paragraph: tracked deletions are left out."""
    out = []
    for node in p.iter():
        if node.tag == W_T and not _inside(node, W_DEL, stop=p):
            out.append(node.text or "")
        elif node.tag == qn("w:tab"):
            out.append("\t")
        elif node.tag in (qn("w:br"), qn("w:cr")):
            out.append("\n")
    return "".join(out)


def _inside(node, tag, stop):
    cur = node.getparent()
    while cur is not None and cur is not stop:
        if cur.tag == tag:
            return True
        cur = cur.getparent()
    return False


def body_blocks(doc):
    """Top-level blocks of the body, in order. Ids (b0, b1, ...) index this list."""
    return [c for c in doc.element.body if c.tag in (W_P, W_TBL, W_SDT)]


def block_kind(el):
    return {W_P: "paragraph", W_TBL: "table", W_SDT: "content_control"}[el.tag]


def table_matrix(tbl):
    """Cell texts row by row (direct rows only, nested tables flattened into the cell)."""
    rows = []
    for tr in tbl.findall(W_TR):
        rows.append([cell_text(tc) for tc in tr.findall(W_TC)])
    return rows


def cell_text(tc):
    return "\n".join(t for t in (para_text(p) for p in tc.iter(W_P)) if t.strip()).strip()


def header_footer_parts(doc):
    """Every header and footer part in the package, whichever section uses it."""
    parts = []
    for rel in doc.part.rels.values():
        if rel.is_external:
            continue
        if rel.reltype in (HEADER_REL, FOOTER_REL):
            kind = "header" if rel.reltype == HEADER_REL else "footer"
            parts.append((kind, str(rel.target_part.partname), rel.target_part))
    return sorted(parts, key=lambda x: x[1])


def part_paragraphs(part):
    return list(part.element.iter(W_P))


def has_field(p):
    return p.find(".//" + qn("w:fldSimple")) is not None or p.find(".//" + qn("w:instrText")) is not None


def field_codes(p):
    codes = [f.get(qn("w:instr"), "") for f in p.iter(qn("w:fldSimple"))]
    codes += [i.text or "" for i in p.iter(qn("w:instrText"))]
    return [c.strip() for c in codes if c.strip()]


def find_revision_history(doc):
    """Locate the revision history table: (block index, header row index, column map).

    A header row is one that has a revision column and a description-of-change column.
    """
    best = None
    for i, el in enumerate(body_blocks(doc)):
        if el.tag != W_TBL:
            continue
        rows = table_matrix(el)
        for r, row in enumerate(rows[:3]):
            cols = classify_history_columns(row)
            if "revision" in cols and "description" in cols:
                best = (i, r, cols)  # the last such table wins: history sits at the end
                break
    return best


def classify_history_columns(header_row):
    cols = {}
    for c, text in enumerate(header_row):
        t = re.sub(r"\s+", " ", text.lower()).strip()
        if not t:
            continue
        if re.search(r"descri|change|summary|reason|detail", t) and "description" not in cols:
            cols["description"] = c
        elif re.search(r"\brev|version", t) and "revision" not in cols:
            cols["revision"] = c
        elif re.search(r"date", t) and "date" not in cols:
            cols["date"] = c
        elif re.search(r"author|originator|prepared|initiat|owner|name|by\b", t) and "author" not in cols:
            cols["author"] = c
        elif re.search(r"dcr|dco|\bco\b|ecn|eco|change order|change no", t) and "change_order" not in cols:
            cols["change_order"] = c
    return cols


def rev_sort_key(rev):
    rev = (rev or "").strip()
    if re.fullmatch(r"\d+(\.\d+)?", rev):
        return (0, float(rev), "")
    return (1, 0.0, rev.upper().rjust(4))


# ---------------------------------------------------------------- writing

class Tracker:
    """Hands out revision marks. With track=False edits are applied silently."""

    def __init__(self, doc, track=True, author="MDSAP Review Agent"):
        self.track = track
        self.author = author
        self.date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        ids = [int(e.get(qn("w:id"))) for e in doc.element.iter(W_INS, W_DEL)
               if (e.get(qn("w:id")) or "").isdigit()]
        self._next = max(ids, default=9000) + 1

    def mark(self, tag):
        el = OxmlElement(tag)
        el.set(qn("w:id"), str(self._next))
        el.set(qn("w:author"), self.author)
        el.set(qn("w:date"), self.date)
        self._next += 1
        return el


def _editable_runs(p):
    """Runs that carry visible text, outside tracked deletions."""
    return [r for r in p.iter(W_R) if not _inside(r, W_DEL, stop=p)]


def _run_text(r):
    return "".join(t.text or "" for t in r.findall(W_T))


def _only_text(r):
    # lastRenderedPageBreak is a layout hint Word rewrites on save, not content
    return all(c.tag in (W_T, qn("w:rPr"), qn("w:lastRenderedPageBreak")) for c in r)


def make_run(text, rpr=None):
    r = OxmlElement("w:r")
    if rpr is not None:
        r.append(copy.deepcopy(rpr))
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if i:
            r.append(OxmlElement("w:br"))
        t = OxmlElement("w:t")
        t.text = line
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        r.append(t)
    return r


def _first_rpr(p):
    for r in p.iter(W_R):
        rpr = r.find(qn("w:rPr"))
        if rpr is not None:
            rpr = copy.deepcopy(rpr)
            for tag in ("w:del", "w:ins", "w:rStyle"):
                if tag == "w:rStyle":
                    continue
                for x in rpr.findall(qn(tag)):
                    rpr.remove(x)
            return rpr
    return None


def _delete_run(r, tk):
    """Remove a run, or mark it as a tracked deletion."""
    parent = r.getparent()
    if not tk.track:
        parent.remove(r)
        return
    for t in r.findall(W_T):
        t.tag = qn("w:delText")
    d = tk.mark("w:del")
    parent.replace(r, d)
    d.append(r)


def _insert_run_after(anchor, new_run, tk):
    node = new_run
    if tk.track:
        node = tk.mark("w:ins")
        node.append(new_run)
    anchor.addnext(node)
    return node


def _split_run(r, at):
    """Split a text-only run at character offset; returns (left, right)."""
    text = _run_text(r)
    right = copy.deepcopy(r)
    for hint in right.findall(qn("w:lastRenderedPageBreak")):
        right.remove(hint)
    for run, part in ((r, text[:at]), (right, text[at:])):
        for t in run.findall(W_T):
            run.remove(t)
        t = OxmlElement("w:t")
        t.text = part
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        run.append(t)
    r.addnext(right)
    return r, right


def replace_in_paragraph(p, find, replace, tk):
    """Replace one occurrence of `find` in a paragraph, keeping the run formatting.

    Returns the number of occurrences found (the caller decides what 0 or >1 means).
    """
    runs = _editable_runs(p)
    full = "".join(_run_text(r) for r in runs)
    count = full.count(find)
    if count != 1:
        return count
    start = full.index(find)
    end = start + len(find)
    pos, hit = 0, []
    for r in runs:
        n = len(_run_text(r))
        if n and pos < end and pos + n > start:
            if not _only_text(r):
                raise ValueError("the text to replace sits in a run with a tab, break, field or "
                                 "drawing; use replace_paragraph or a narrower 'find'")
            s, e = max(start - pos, 0), min(end - pos, n)
            if s > 0:
                _, r = _split_run(r, s)
                e -= s
            if e < len(_run_text(r)):
                r, _ = _split_run(r, e)
            hit.append(r)
        pos += n
    last = hit[-1]
    rpr = hit[0].find(qn("w:rPr"))
    anchor = last
    if replace:
        new = make_run(replace, rpr)
        _insert_run_after(anchor, new, tk)
    for r in hit:
        _delete_run(r, tk)
    return 1


def set_paragraph_text(p, text, tk):
    """Replace the whole text of a paragraph, keeping paragraph and first-run formatting."""
    rpr = _first_rpr(p)
    runs = _editable_runs(p)
    new = make_run(text, rpr)
    if runs:
        _insert_run_after(runs[-1], new, tk)
        for r in runs:
            _delete_run(r, tk)
    else:
        node = new
        if tk.track:
            node = tk.mark("w:ins")
            node.append(new)
        p.append(node)


def new_paragraph_like(model, text, tk):
    """A new paragraph with the model's paragraph and run formatting."""
    p = OxmlElement("w:p")
    ppr = model.find(qn("w:pPr"))
    if ppr is not None:
        ppr = copy.deepcopy(ppr)
        for x in ppr.findall(qn("w:sectPr")):
            ppr.remove(x)
        p.append(ppr)
    if tk.track:
        if ppr is None:
            ppr = OxmlElement("w:pPr")
            p.append(ppr)
        rpr = ppr.find(qn("w:rPr"))
        if rpr is None:
            rpr = OxmlElement("w:rPr")
            ppr.append(rpr)
        rpr.insert(0, tk.mark("w:ins"))
    run = make_run(text, _first_rpr(model))
    if tk.track:
        ins = tk.mark("w:ins")
        ins.append(run)
        p.append(ins)
    else:
        p.append(run)
    return p


def delete_paragraph(p, tk):
    if not tk.track:
        p.getparent().remove(p)
        return
    for r in _editable_runs(p):
        _delete_run(r, tk)
    ppr = p.find(qn("w:pPr"))
    if ppr is None:
        ppr = OxmlElement("w:pPr")
        p.insert(0, ppr)
    rpr = ppr.find(qn("w:rPr"))
    if rpr is None:
        rpr = OxmlElement("w:rPr")
        ppr.append(rpr)
    rpr.insert(0, tk.mark("w:del"))


def set_cell_text(tc, text, tk):
    """Put text in a table cell: first paragraph keeps its formatting, the rest go."""
    paras = tc.findall(W_P)
    if not paras:
        p = OxmlElement("w:p")
        tc.append(p)
        paras = [p]
    if para_text(paras[0]) == text and len(paras) == 1:
        return
    set_paragraph_text(paras[0], text, tk)
    for extra in paras[1:]:
        if para_text(extra).strip():
            delete_paragraph(extra, tk)
        else:
            tc.remove(extra)


def clone_row(tr, values, tk):
    """Copy a table row (formatting and all), fill it, mark it as inserted."""
    new = copy.deepcopy(tr)
    # a copied row must not carry the model row's tracked marks or text
    for d in list(new.iter(W_DEL)):
        d.getparent().remove(d)
    for tc, val in zip(new.findall(W_TC), values):
        paras = tc.findall(W_P)
        for extra in paras[1:]:
            tc.remove(extra)
        if paras:
            for child in list(paras[0]):
                if child.tag != qn("w:pPr"):
                    paras[0].remove(child)
    cells = new.findall(W_TC)
    models = tr.findall(W_TC)
    for i, tc in enumerate(cells):
        val = values[i] if i < len(values) else ""
        if not val:
            continue
        p = tc.find(W_P)
        rpr = _first_rpr(models[i]) if i < len(models) else None
        run = make_run(val, rpr)
        if tk.track:
            ins = tk.mark("w:ins")
            ins.append(run)
            p.append(ins)
        else:
            p.append(run)
    if tk.track:
        trpr = new.find(qn("w:trPr"))
        if trpr is None:
            trpr = OxmlElement("w:trPr")
            new.insert(0, trpr)
            tblprex = new.find(qn("w:tblPrEx"))
            if tblprex is not None:  # schema order: tblPrEx before trPr
                new.remove(trpr)
                tblprex.addnext(trpr)
        for x in trpr.findall(W_INS):
            trpr.remove(x)
        trpr.append(tk.mark("w:ins"))
    return new
