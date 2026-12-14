#!/usr/bin/env python3
"""Apply an APPROVED change plan to a Pillar SOP / WI (.docx).

    python3 apply_sop_updates.py <file.docx> <changes.json> --out-dir <dir>

Writes two files, the source file is never modified:
  <name>_redline.docx  every change as a Word tracked change (author "MDSAP Review Agent")
  <name>_clean.docx    the same changes applied without marks

The plan must carry the human reviewer's approval, and every edit must name a finding
that the reviewer approved; otherwise nothing is written. Block ids (b12, ...) come
from extract_sop.py run on the SAME source file.

changes.json
{
  "source_revision": "4",
  "new_revision": "5",
  "approval": {"approved_by": "Name, role", "date": "2026-12-14",
               "findings_approved": ["G-01", "G-03"]},
  "header": {"replacements": [{"find": "Rev. 4", "replace": "Rev. 5"}]},   # optional:
           # left out, the revision next to "Rev"/"Revision" is found in every header
           # and footer part and changed from source_revision to new_revision.
           # {"find","replace","whole_paragraph":true} changes a cell holding only "4".
  "revision_history": {"values": {"revision": "5", "date": "", "description": "...",
                                  "author": "", "change_order": ""},
                       "position": "auto"},        # auto | top | bottom; or "cells": [...]
  "edits": [
    {"finding": "G-01", "op": "replace_text", "block": "b14", "find": "old", "replace": "new"},
    {"finding": "G-01", "op": "replace_paragraph", "block": "b15", "expect": "start of current text", "text": "new text"},
    {"finding": "G-03", "op": "insert_after", "block": "b20", "like": "b19", "paragraphs": ["new para 1", "new para 2"]},
    {"finding": "G-03", "op": "insert_before", "block": "b20", "paragraphs": ["..."]},
    {"finding": "G-03", "op": "delete", "block": "b22", "expect": "start of current text"},
    {"finding": "G-03", "op": "set_cell", "block": "b7", "row": 2, "col": 1, "expect": "", "text": "..."},
    {"finding": "G-03", "op": "add_row", "block": "b7", "after_row": 3, "values": ["a", "b"]}
  ]
}
Row and column numbers count from 0 and refer to the source file, even after other
edits in the same plan have added rows. Two rows added after the same row end up in
reverse plan order. "like" names the paragraph whose formatting (style, numbering, indent) new paragraphs
copy; it defaults to the anchor block when that is a paragraph.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import docx

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sopdocx as sx  # noqa: E402


class PlanError(Exception):
    pass


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def check_plan(plan):
    ap = plan.get("approval") or {}
    if not norm(ap.get("approved_by")) or not norm(ap.get("date")):
        raise PlanError("No reviewer approval in the plan (approval.approved_by and approval.date). "
                        "Changes are applied only after the human reviewer has approved them.")
    approved = set(ap.get("findings_approved") or [])
    if not approved:
        raise PlanError("approval.findings_approved is empty: list the finding ids the reviewer approved.")
    for n, e in enumerate(plan.get("edits", []), 1):
        if e.get("finding") not in approved:
            raise PlanError(f"edit {n} ({e.get('op')} {e.get('block')}) is for finding "
                            f"{e.get('finding')!r}, which the reviewer did not approve.")
    if not norm(plan.get("new_revision")):
        raise PlanError("new_revision is missing.")
    if not plan.get("revision_history") and not plan.get("skip_revision_history"):
        raise PlanError("revision_history is missing: a content change needs a revision history entry.")


def expect_ok(current, expect, what):
    if expect is None:
        raise PlanError(f"{what}: 'expect' (the start of the current text) is required for this operation.")
    if not norm(current).startswith(norm(expect)):
        raise PlanError(f"{what}: the block does not hold the expected text.\n"
                        f"   expected start: {norm(expect)[:90]!r}\n   found:          {norm(current)[:90]!r}\n"
                        "   Re-run extract_sop.py on this file and rebuild the plan.")


def apply_edits(doc, plan, tk, log):
    blocks = sx.body_blocks(doc)

    def block(bid, kinds):
        m = re.fullmatch(r"b(\d+)", str(bid))
        if not m or int(m.group(1)) >= len(blocks):
            raise PlanError(f"unknown block id {bid!r}")
        el = blocks[int(m.group(1))]
        if sx.block_kind(el) not in kinds:
            raise PlanError(f"{bid} is a {sx.block_kind(el)}; this operation needs {' or '.join(kinds)}")
        return el

    # row numbers in the plan refer to the source file, whatever rows earlier edits added
    source_rows = {i: el.findall(sx.W_TR) for i, el in enumerate(blocks) if el.tag == sx.W_TBL}

    def rows_of(tbl):
        return source_rows[blocks.index(tbl)]

    def cell(tbl, e, what):
        rows = rows_of(tbl)
        try:
            return rows[e["row"]].findall(sx.W_TC)[e["col"]]
        except (IndexError, KeyError):
            raise PlanError(f"{what}: no cell at row {e.get('row')} col {e.get('col')}")

    for n, e in enumerate(plan.get("edits", []), 1):
        op, bid = e.get("op"), e.get("block")
        what = f"edit {n} [{e.get('finding')}] {op} {bid}"
        if op == "replace_text":
            el = block(bid, ("paragraph", "table"))
            scope = el
            if el.tag == sx.W_TBL and "row" in e:
                scope = cell(el, e, what)
            paras = [el] if el.tag == sx.W_P else list(scope.iter(sx.W_P))
            hits = [p for p in paras if e["find"] in sx.para_text(p)]
            if len(hits) != 1:
                raise PlanError(f"{what}: 'find' text occurs in {len(hits)} paragraphs of the block, need exactly 1: "
                                f"{e['find'][:80]!r}")
            try:
                c = sx.replace_in_paragraph(hits[0], e["find"], e.get("replace", ""), tk)
            except ValueError as err:
                raise PlanError(f"{what}: {err}")
            if c != 1:
                raise PlanError(f"{what}: 'find' text occurs {c} times in the paragraph, need exactly 1 "
                                "(lengthen it until it is unique; text split by a tab or field cannot be matched)")
        elif op == "replace_paragraph":
            el = block(bid, ("paragraph",))
            expect_ok(sx.para_text(el), e.get("expect"), what)
            sx.set_paragraph_text(el, e["text"], tk)
        elif op in ("insert_after", "insert_before"):
            el = block(bid, ("paragraph", "table"))
            like = block(e["like"], ("paragraph",)) if e.get("like") else el
            if like.tag != sx.W_P:
                raise PlanError(f"{what}: the anchor is a table, so 'like' must name a paragraph to copy formatting from")
            new = [sx.new_paragraph_like(like, t, tk) for t in e["paragraphs"]]
            if op == "insert_after":
                for p in reversed(new):
                    el.addnext(p)
            else:
                for p in new:
                    el.addprevious(p)
        elif op == "delete":
            el = block(bid, ("paragraph",))
            expect_ok(sx.para_text(el), e.get("expect"), what)
            sx.delete_paragraph(el, tk)
        elif op == "set_cell":
            el = block(bid, ("table",))
            tc = cell(el, e, what)
            expect_ok(sx.cell_text(tc), e.get("expect"), what)
            sx.set_cell_text(tc, e["text"], tk)
        elif op == "add_row":
            el = block(bid, ("table",))
            rows = rows_of(el)
            after = e.get("after_row", len(rows) - 1)
            if not 0 <= after < len(rows):
                raise PlanError(f"{what}: after_row {after} is outside the table")
            rows[after].addnext(sx.clone_row(rows[after], e["values"], tk))
        else:
            raise PlanError(f"{what}: unknown op")
        log.append(f"ok   {what}")


def update_header(doc, plan, tk, log):
    old, new = norm(str(plan.get("source_revision", ""))), norm(str(plan["new_revision"]))
    cfg = plan.get("header") or {}
    if cfg.get("skip"):
        log.append("skip header (header.skip set)")
        return
    reps = cfg.get("replacements")
    total = 0
    for kind, name, part in sx.header_footer_parts(doc):
        for p in sx.part_paragraphs(part):
            text = sx.para_text(p)
            todo = []
            if reps:
                for r in reps:
                    if r.get("parts", "both") not in ("both", kind):
                        continue
                    if r.get("whole_paragraph"):
                        if norm(text) == norm(r["find"]):
                            todo.append((r["find"], r["replace"]))
                    elif r["find"] in text:
                        todo.append((r["find"], r["replace"]))
            else:
                if not old:
                    raise PlanError("source_revision is needed to find the revision in the header")
                for m in sx.REV_RE.finditer(text):
                    if m.group(2) == old:
                        todo.append((m.group(0), m.group(1) + new))
            for find, repl in todo:
                try:
                    c = sx.replace_in_paragraph(p, find, repl, tk)
                except ValueError as err:
                    raise PlanError(f"header {name}: {err}")
                if c != 1:
                    raise PlanError(f"header {name}: {find!r} occurs {c} times in one paragraph "
                                    "(the text may be split by a field); give header.replacements explicitly")
                total += 1
                log.append(f"ok   {kind} {name}: {find!r} -> {repl!r}")
    if total == 0:
        raise PlanError("No revision was changed in any header or footer. The revision may sit in its own "
                        "table cell (use header.replacements with whole_paragraph) or in a field / document "
                        "property (change it in Word); see 'headers_and_footers' in extract.json.")


def update_history(doc, plan, tk, log):
    cfg = plan.get("revision_history")
    if not cfg:
        log.append("skip revision history (skip_revision_history set)")
        return
    blocks = sx.body_blocks(doc)
    if cfg.get("table"):
        idx = int(str(cfg["table"]).lstrip("b"))
        rows = sx.table_matrix(blocks[idx])
        hrow, cols = next(((r, sx.classify_history_columns(row)) for r, row in enumerate(rows[:3])
                           if "revision" in sx.classify_history_columns(row)), (0, {}))
    else:
        found = sx.find_revision_history(doc)
        if not found:
            raise PlanError("Revision history table not found; name it with revision_history.table (block id).")
        idx, hrow, cols = found
    tbl = blocks[idx]
    trs = tbl.findall(sx.W_TR)
    width = max(len(tr.findall(sx.W_TC)) for tr in trs)
    if "cells" in cfg:
        values = list(cfg["cells"]) + [""] * (width - len(cfg["cells"]))
    else:
        values = [""] * width
        unknown = [k for k in cfg.get("values", {}) if k not in cols]
        if unknown:
            raise PlanError(f"revision history has no column for {unknown}; its columns are {cols}. "
                            "Use revision_history.cells (one value per column, left to right).")
        for k, v in cfg.get("values", {}).items():
            values[cols[k]] = v
    rev_col = cols.get("revision", 0)
    matrix = sx.table_matrix(tbl)
    data = [(i, r) for i, r in enumerate(matrix) if i > hrow]
    if any(norm(r[rev_col]) == norm(values[rev_col]) for _, r in data if rev_col < len(r) and norm(r[rev_col])):
        raise PlanError(f"The revision history already has an entry for revision {values[rev_col]!r}.")
    filled = [(i, r) for i, r in data if any(norm(c) for c in r)]
    empty = [(i, r) for i, r in data if not any(norm(c) for c in r)]
    pos = cfg.get("position", "auto")
    if pos == "auto":
        pos = "bottom"
        if len(filled) >= 2 and sx.rev_sort_key(filled[0][1][rev_col]) > sx.rev_sort_key(filled[-1][1][rev_col]):
            pos = "top"
    if pos == "bottom" and empty and (not filled or empty[0][0] > filled[-1][0]):
        # the template keeps blank rows for future entries: fill the first one
        for tc, v in zip(trs[empty[0][0]].findall(sx.W_TC), values):
            if v:
                sx.set_cell_text(tc, v, tk)
        log.append(f"ok   revision history b{idx}: filled blank row {empty[0][0]} with {values}")
        return
    model = trs[filled[-1][0]] if filled else trs[-1]
    if pos == "top":
        model = trs[filled[0][0]] if filled else trs[hrow]
        trs[hrow].addnext(sx.clone_row(model, values, tk))
    else:
        model.addnext(sx.clone_row(model, values, tk))
    log.append(f"ok   revision history b{idx}: added row at {pos}: {values}")


def out_name(src, plan, name):
    if name:
        return name
    stem = Path(src).stem
    old, new = norm(str(plan.get("source_revision", ""))), norm(str(plan["new_revision"]))
    pat = re.compile(r"(?i)(\brev(?:ision)?[\s._-]*)" + re.escape(old) + r"\b") if old else None
    if pat and pat.search(stem):
        return pat.sub(lambda m: m.group(1) + new, stem, count=1)
    return f"{stem}_Rev{new}"


def verify(path, plan):
    """Re-open the written file and read back what a reviewer will check first."""
    doc = docx.Document(path)
    new = norm(str(plan["new_revision"]))
    revs = set()  # headers only: a footer may carry the template's own revision
    for kind, _, part in sx.header_footer_parts(doc):
        if kind != "header":
            continue
        text = "\n".join(sx.para_text(p) for p in sx.part_paragraphs(part))
        revs |= {m.group(2) for m in sx.REV_RE.finditer(text)}
    hist = sx.find_revision_history(doc)
    latest = None
    if hist:
        idx, hrow, cols = hist
        rows = sx.table_matrix(sx.body_blocks(doc)[idx])[hrow + 1:]
        vals = [r[cols["revision"]] for r in rows if norm(r[cols["revision"]])]
        latest = max(vals, key=sx.rev_sort_key) if vals else None
    ok = (not revs or revs == {new}) and (latest is None or norm(latest) == new or plan.get("skip_revision_history"))
    return ok, f"header revisions {sorted(revs) or 'not readable as text'}, history latest {latest!r}, expected {new!r}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("docx")
    ap.add_argument("changes")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--name", help="base name of the output files (default: source name with the new revision)")
    ap.add_argument("--author", default="MDSAP Review Agent", help="author shown on the tracked changes")
    a = ap.parse_args()

    plan = json.loads(Path(a.changes).read_text(encoding="utf-8"))
    out_dir = Path(a.out_dir)
    try:
        check_plan(plan)
        results = []
        for suffix, track in (("redline", True), ("clean", False)):
            doc = docx.Document(a.docx)  # a fresh copy each time: block ids refer to the source
            tk = sx.Tracker(doc, track=track, author=a.author)
            log = []
            apply_edits(doc, plan, tk, log)
            update_history(doc, plan, tk, log)
            update_header(doc, plan, tk, log)
            results.append((suffix, doc, log))
    except PlanError as err:
        sys.exit(f"NOTHING WRITTEN.\n{err}")

    out_dir.mkdir(parents=True, exist_ok=True)
    base = out_name(a.docx, plan, a.name)
    failed = False
    for suffix, doc, log in results:
        path = out_dir / f"{base}_{suffix}.docx"
        if path.resolve() == Path(a.docx).resolve():
            sys.exit("Refusing to overwrite the source file.")
        doc.save(path)
        if suffix == "redline":
            print("\n".join(log))
        ok, msg = verify(path, plan)
        failed |= not ok
        print(f"{'VERIFIED' if ok else 'CHECK   '} {path}: {msg}")
    ap_ = plan["approval"]
    print(f"Approved by {ap_['approved_by']} on {ap_['date']}; findings {', '.join(ap_['findings_approved'])}.")
    if failed:
        sys.exit(2)


if __name__ == "__main__":
    main()
