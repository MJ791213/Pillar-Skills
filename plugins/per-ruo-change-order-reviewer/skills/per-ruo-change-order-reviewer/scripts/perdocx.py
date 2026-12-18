"""Shared helpers for the PER (RUO Change Order) document review scripts.

Reading uses python-docx + lxml. Nothing here writes to a source file.
"""
import copy
import re
from pathlib import Path

from docx.oxml import OxmlElement
from docx.oxml.ns import qn

W_P, W_TBL, W_SDT, W_R, W_T = (qn(f"w:{t}") for t in ("p", "tbl", "sdt", "r", "t"))
W_TR, W_TC, W_DEL, W_INS = (qn(f"w:{t}") for t in ("tr", "tc", "del", "ins"))
HEADER_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/header"
FOOTER_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer"
CUSTOM_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties"

RED = "FF0000"
ORANGE = "E36C0A"

# Prefixes that belong to standards bodies and regulations, never to a Pillar document.
NOT_DOC_PREFIX = {"ISO", "IEC", "EN", "CLSI", "CFR", "ASTM", "ANSI", "AAMI", "USP", "ICH", "MDCG",
                  "IVDR", "MDR", "GHTF", "IMDRF", "EP", "MM", "QMS", "GP", "CAS", "UN", "PCR", "DNA",
                  "RNA", "NGS", "COVID", "SARS", "HIV", "HPV", "REV", "PAGE", "FDA", "EU", "EC", "BS",
                  "DIN", "JIS", "CAP", "CLIA", "NIST", "GS1", "UDI", "MEDDEV", "UTF", "SHA", "MD"}
DOC_ID_RE = re.compile(
    r"(?<![A-Za-z0-9-])((?i:form)[- ]?\d{3,5}|[A-Z]{2,5}-(?:\d{2,}|\d(?=\.\d))(?:\.\d+){0,3}(?:-\d+)?)"
    r"(?![A-Za-z0-9])")
REV_PATTERN = (r"\b(?i:rev(?:ision)?\.?|ver(?:sion)?\.?)\s*(?i:no\.?|number|#)?\s*[:.]?\s*"
               r"(\d{1,3}(?:\.\d{1,2})?|[A-Z]{1,2})(?![A-Za-z0-9])")
REV_RE = re.compile(REV_PATTERN)
SECTION_REF_RE = re.compile(r"(?i)(?:\bsections?|\bsec\.|\bclauses?|\bstep|§)\s*(\d+(?:\.\d+)*)")
PLACEHOLDER_RE = re.compile(r"(?i)\b(tbd|tba|draft|pending|xx+|\?\?+|to be determined|to be confirmed)\b")


# ------------------------------------------------------------------ text

def squash(text):
    return re.sub(r"\s+", " ", text or "").strip()


def norm_title(text):
    """Letters and digits only, lower case: 'the same words' comparison."""
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def norm_doc_id(doc_id):
    """Form 0344, FORM-0344 and Form-0344 are the same document."""
    return re.sub(r"[\s-]+", "-", (doc_id or "").strip()).upper()


def doc_ids_in(text):
    out = []
    for m in DOC_ID_RE.finditer(text or ""):
        raw = m.group(1)
        prefix = re.match(r"[A-Za-z]+", raw).group(0).upper()
        if prefix in NOT_DOC_PREFIX:
            continue
        nid = norm_doc_id(raw)
        if nid not in out:
            out.append(nid)
    return out


def revisions_in(text):
    return [m.group(1) for m in REV_RE.finditer(text or "")]


def rev_sort_key(rev):
    rev = (rev or "").strip()
    if re.fullmatch(r"\d+(\.\d+)?", rev):
        return (0, float(rev), "")
    return (1, 0.0, rev.upper().rjust(4))


def rev_major(rev):
    rev = (rev or "").strip().upper()
    m = re.fullmatch(r"0*(\d+)(?:\.\d+)?", rev)
    return m.group(1) if m else rev


def clean_file_name(path_or_name):
    """Real file name of an upload: drop the 8-hex upload prefix, read '_' as a space."""
    name = Path(str(path_or_name)).name
    stripped = re.sub(r"^[0-9a-f]{8}-", "", name)
    if stripped != name:                     # an upload: it also turned the spaces into '_'
        name = stripped.replace("_", " ")
    stem = Path(name).stem.replace("_", " ")
    return name, squash(stem)


# ------------------------------------------------------------------ docx reading

def _inside(node, tag, stop):
    cur = node.getparent()
    while cur is not None and cur is not stop:
        if cur.tag == tag:
            return True
        cur = cur.getparent()
    return False


def para_text(p):
    """Visible text of a paragraph. Tracked deletions and field codes are left out."""
    out = []
    for node in p.iter():
        if node.tag == W_T and not _inside(node, W_DEL, stop=p):
            out.append(node.text or "")
        elif node.tag == qn("w:tab"):
            out.append("\t")
        elif node.tag in (qn("w:br"), qn("w:cr")):
            out.append("\n")
        elif node.tag == qn("w:noBreakHyphen"):
            out.append("-")
    return "".join(out)


def cell_text(tc):
    return "\n".join(t for t in (para_text(p) for p in tc.iter(W_P)) if t.strip()).strip()


def table_matrix(tbl):
    return [[cell_text(tc) for tc in tr.findall(W_TC)] for tr in tbl.findall(W_TR)]


def body_blocks(doc):
    """Top-level blocks of the body in order; content controls are opened up."""
    out = []

    def walk(parent):
        for c in parent:
            if c.tag in (W_P, W_TBL):
                out.append(c)
            elif c.tag == W_SDT:
                content = c.find(qn("w:sdtContent"))
                if content is not None:
                    walk(content)
    walk(doc.element.body)
    return out


def header_footer_parts(doc):
    parts = []
    for rel in doc.part.rels.values():
        if rel.is_external:
            continue
        if rel.reltype in (HEADER_REL, FOOTER_REL):
            kind = "header" if rel.reltype == HEADER_REL else "footer"
            parts.append((kind, str(rel.target_part.partname), rel.target_part))
    return sorted(parts, key=lambda x: x[1])


def field_codes(el):
    codes = [f.get(qn("w:instr"), "") for f in el.iter(qn("w:fldSimple"))]
    codes += [i.text or "" for i in el.iter(qn("w:instrText"))]
    return [squash(c) for c in codes if squash(c)]


def custom_properties(doc):
    """Properties the eQMS stamps into the file (##TITLE##, ##NUMBER##, ##REVISION##...)."""
    props = {}
    for rel in doc.part.package.rels.values():
        if rel.reltype != CUSTOM_REL:
            continue
        from lxml import etree
        root = etree.fromstring(rel.target_part.blob)
        for prop in root:
            name = prop.get("name")
            value = "".join(prop.itertext()).strip()
            if name:
                props[name] = value
    return props


def classify_history_columns(header_row):
    cols = {}
    for c, text in enumerate(header_row):
        t = squash(text).lower()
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
        elif re.search(r"dcr|dco|per\b|\bco\b|ecn|eco|change order|change no", t) and "change_order" not in cols:
            cols["change_order"] = c
    return cols


def find_revision_history(blocks):
    """(block index, header row index, column map) of the revision history table, or None."""
    best = None
    for i, el in enumerate(blocks):
        if el.tag != W_TBL:
            continue
        rows = table_matrix(el)
        for r, row in enumerate(rows[:3]):
            cols = classify_history_columns(row)
            if "revision" in cols and "description" in cols:
                best = (i, r, cols)      # the last such table wins
                break
    return best


def latest_history_row(tbl, hrow, cols, revision=None):
    """Row index of the entry with the highest revision, or of the entry for `revision`."""
    rows = table_matrix(tbl)
    best, best_key = None, None
    for r in range(hrow + 1, len(rows)):
        row = rows[r]
        rev = row[cols["revision"]].strip() if cols["revision"] < len(row) else ""
        if not rev:
            continue
        m = re.search(r"(\d{1,3}(?:\.\d{1,2})?|\b[A-Z]{1,2}\b)", rev)
        value = m.group(1) if m else rev
        if revision is not None:
            if rev_major(value) == rev_major(str(revision)):
                best = r
            continue
        key = rev_sort_key(value)
        if best_key is None or key >= best_key:
            best, best_key = r, key
    return best


# ------------------------------------------------------------------ docx writing

def make_run(text, rpr=None, color=None, bold=None, italic=None):
    r = OxmlElement("w:r")
    rpr = copy.deepcopy(rpr) if rpr is not None else OxmlElement("w:rPr")
    for tag in ("w:color", "w:highlight", "w:ins", "w:del", "w:rPrChange", "w:vanish", "w:strike"):
        for x in rpr.findall(qn(tag)):
            rpr.remove(x)
    for flag, tag in ((bold, "w:b"), (italic, "w:i")):
        if flag is None:
            continue
        for x in rpr.findall(qn(tag)):
            rpr.remove(x)
        if flag:
            _insert_in_order(rpr, OxmlElement(tag))
    if color:
        c = OxmlElement("w:color")
        c.set(qn("w:val"), color)
        _insert_in_order(rpr, c)
    r.append(rpr)
    for i, line in enumerate(text.split("\n")):
        if i:
            r.append(OxmlElement("w:br"))
        t = OxmlElement("w:t")
        t.text = line
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        r.append(t)
    return r


# Order of the children of w:rPr that matter here (CT_RPr sequence).
_RPR_ORDER = ["rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps", "strike", "dstrike",
              "outline", "shadow", "emboss", "imprint", "noProof", "snapToGrid", "vanish", "webHidden",
              "color", "spacing", "w", "kern", "position", "sz", "szCs", "highlight", "u", "effect",
              "bdr", "shd", "fitText", "vertAlign", "rtl", "cs", "em", "lang", "eastAsianLayout",
              "specVanish", "oMath"]


def _insert_in_order(rpr, child):
    rank = {qn(f"w:{n}"): i for i, n in enumerate(_RPR_ORDER)}
    mine = rank.get(child.tag, len(_RPR_ORDER))
    for i, existing in enumerate(rpr):
        if rank.get(existing.tag, len(_RPR_ORDER)) > mine:
            rpr.insert(i, child)
            return
    rpr.append(child)


def first_rpr(el):
    """Run properties of the first run that has visible text."""
    for r in el.iter(W_R):
        if _inside(r, W_DEL, stop=el):
            continue
        if any((t.text or "").strip() for t in r.findall(W_T)):
            rpr = r.find(qn("w:rPr"))
            return copy.deepcopy(rpr) if rpr is not None else None
    return None


def clone_ppr(p, keep_numbering=False):
    ppr = p.find(qn("w:pPr")) if p is not None else None
    if ppr is None:
        return None
    ppr = copy.deepcopy(ppr)
    drop = ["w:sectPr", "w:pPrChange", "w:rPr", "w:pageBreakBefore", "w:keepNext"]
    if not keep_numbering:
        drop.append("w:numPr")
    for tag in drop:
        for x in ppr.findall(qn(tag)):
            ppr.remove(x)
    return ppr


def new_paragraph(text, ppr=None, rpr=None, color=None, bold=None, italic=None):
    p = OxmlElement("w:p")
    if ppr is not None:
        p.append(copy.deepcopy(ppr))
    p.append(make_run(text, rpr, color=color, bold=bold, italic=italic))
    return p
