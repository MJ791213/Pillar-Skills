#!/usr/bin/env python3
"""Compare two revisions of one document and test the newer revision history against the differences.

    python3 compare_revisions.py <extract A> <extract B> --out <dir> [--force]

Give the two extract.json files (from extract_doc.py) in any order. Which revision is the
newer one is decided by the revision in the page header; the revision history and the file
name are only used when a header shows no revision. The script stops when the two files are
not the same document or the order cannot be decided (use --force only when the user has
confirmed the order: the first file is then taken as the older one).

Writes:
  <dir>/diff.json  old / new identity, every difference in the body (reworded, added,
                   removed, moved), each listed update of the newer revision history entry
                   with the differences that support it, `listed_not_found` (listed, no
                   difference behind it), `changed_not_listed` (substantive difference, no
                   listed update), and what happened to the earlier history entries
  <dir>/diff.md    the same, to read

The matching of listed updates to differences is a keyword suggestion. Read both lists
before reporting.
"""
import argparse
import difflib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import perdocx as px  # noqa: E402

STOP = set("the a an and or of to in on at for with by is are was be been as that this these those from it its "
           "into than then not no if per each all any section sections updated update added add removed remove "
           "revised revise changed change new table step steps statement text reference references".split())
MODALS = r"\b(shall|must|should|may|can|will|required|recommended|optional)\b"
ADMIN_RE = re.compile(r"(?i)\b(administrative|editorial|formatting|format|typo|typographical|grammar|"
                      r"no change to content|periodic review)\b")


def units(extract):
    """Body content as comparable lines: paragraphs and table rows, history and TOC left out."""
    out = []
    for b in extract["blocks"]:
        if b.get("is_revision_history") or b.get("toc"):
            continue
        base = {"section": b.get("section"), "section_title": b.get("section_title")}
        if b["kind"] == "paragraph":
            t = px.squash(b.get("text", ""))
            if t:
                out.append({**base, "block": b["id"], "text": t, "heading": bool(b.get("is_heading"))})
        else:
            for r, row in enumerate(b["rows"]):
                t = " | ".join(px.squash(c) for c in row)
                if t.strip(" |"):
                    out.append({**base, "block": f"{b['id']}.r{r}", "text": t, "heading": False, "table": True})
    return out


def key(text):
    """What two lines are compared on: leading numbers, case, spacing and punctuation ignored."""
    t = re.sub(r"^\s*\d+(?:\.\d+)*\.?\s+", "", text)
    return re.sub(r"[^a-z0-9%°µμ<>≤≥±]+", " ", t.lower()).strip()


def numbers(text):
    return re.findall(r"(?<![\w.])[-\u2212]?\d+(?:\.\d+)?(?:\s?(?:%|°\s?[CF]|[µμu]?[LlMg]\b|[nm][gMLl]\b|"
                      r"min(?:utes?)?\b|h(?:ours?|rs?)?\b|days?\b|weeks?\b|months?\b|years?\b|sec(?:onds?)?\b|"
                      r"rpm\b|cycles?\b|bp\b))?", text)


def words(text):
    return {w[:5] for w in re.findall(r"[a-z]{3,}", text.lower()) if w not in STOP}


def classify(old, new):
    """Is a difference substantive, and why."""
    reasons = []
    if old is not None and new is not None:
        if key(old) == key(new):
            if re.match(r"^\s*(\d+(?:\.\d+)*)", old) and re.match(r"^\s*(\d+(?:\.\d+)*)", new) and \
               re.match(r"^\s*(\d+(?:\.\d+)*)", old).group(1) != re.match(r"^\s*(\d+(?:\.\d+)*)", new).group(1):
                return False, ["renumbered"]
            return False, ["capitals, spacing or punctuation only"]
        on, nn = numbers(old), numbers(new)
        if sorted(on) != sorted(nn):
            reasons.append("value changed: " + ", ".join(sorted(set(on) - set(nn))) + " -> " + ", ".join(sorted(set(nn) - set(on))))
        om, nm = re.findall(MODALS, old.lower()), re.findall(MODALS, new.lower())
        if sorted(om) != sorted(nm):
            reasons.append(f"requirement wording changed: {', '.join(om) or 'none'} -> {', '.join(nm) or 'none'}")
        od, nd = set(px.doc_ids_in(old)), set(px.doc_ids_in(new))
        if od != nd:
            reasons.append("referenced document changed: " + ", ".join(sorted(od ^ nd)))
        if bool(re.search(r"\bnot\b|\bnever\b|\bno\b", old.lower())) != bool(re.search(r"\bnot\b|\bnever\b|\bno\b", new.lower())):
            reasons.append("a negation was added or removed")
        ratio = difflib.SequenceMatcher(None, key(old), key(new)).ratio()
        if not reasons and ratio < 0.85:
            reasons.append("reworded (read both: the meaning may have changed)")
        return bool(reasons), reasons or ["minor rewording"]
    text = new if new is not None else old
    if len(key(text).split()) >= 3 or numbers(text):
        return True, ["content " + ("added" if new is not None else "removed")]
    return False, ["short line " + ("added" if new is not None else "removed")]


def word_delta(old, new):
    a, b = old.split(), new.split()
    removed, added = [], []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b).get_opcodes():
        if tag in ("replace", "delete"):
            removed.append(" ".join(a[i1:i2]))
        if tag in ("replace", "insert"):
            added.append(" ".join(b[j1:j2]))
    return {"removed": removed, "added": added}


def diff(old_units, new_units):
    a, b = [key(u["text"]) for u in old_units], [key(u["text"]) for u in new_units]
    changes, gone, came = [], [], []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            for o, n in zip(old_units[i1:i2], new_units[j1:j2]):
                if o["text"] != n["text"]:
                    sub, why = classify(o["text"], n["text"])
                    if why == ["renumbered"]:
                        changes.append({"kind": "renumbered", "old": o, "new": n, "substantive": False, "why": why})
            continue
        olds, news = list(range(i1, i2)), list(range(j1, j2))
        pairs = []
        for i in olds:                                    # pair the lines that are most alike
            best, score = None, 0.55
            for j in news:
                if any(j == pj for _, pj in pairs):
                    continue
                s = difflib.SequenceMatcher(None, a[i], b[j]).ratio()
                if s > score:
                    best, score = j, s
            if best is not None:
                pairs.append((i, best))
        for i, j in pairs:
            o, n = old_units[i], new_units[j]
            sub, why = classify(o["text"], n["text"])
            changes.append({"kind": "reworded", "old": o, "new": n, "substantive": sub, "why": why,
                            "delta": word_delta(o["text"], n["text"])})
        gone += [i for i in olds if i not in [p[0] for p in pairs]]
        came += [j for j in news if j not in [p[1] for p in pairs]]
    # a line removed in one place and added in another was moved, not changed
    moved = []
    for i in list(gone):
        for j in list(came):
            if a[i] and a[i] == b[j]:
                moved.append((i, j))
                gone.remove(i)
                came.remove(j)
                break
    for i, j in moved:
        o, n = old_units[i], new_units[j]
        if o["section"] != n["section"]:
            changes.append({"kind": "moved", "old": o, "new": n, "substantive": len(a[i].split()) >= 3,
                            "why": [f"moved from section {o['section']} to section {n['section']}"]})
    for i in gone:
        sub, why = classify(old_units[i]["text"], None)
        kind = "section_removed" if old_units[i]["heading"] else "removed"
        changes.append({"kind": kind, "old": old_units[i], "new": None, "substantive": sub or kind == "section_removed", "why": why})
    for j in came:
        sub, why = classify(None, new_units[j]["text"])
        kind = "section_added" if new_units[j]["heading"] else "added"
        changes.append({"kind": kind, "old": None, "new": new_units[j], "substantive": sub or kind == "section_added", "why": why})

    def order(c):
        u = c["new"] or c["old"]
        m = re.match(r"b(\d+)(?:\.r(\d+))?", u["block"])
        return (0 if c["new"] else 1, int(m.group(1)), int(m.group(2) or 0))
    changes.sort(key=order)
    for n, c in enumerate(changes, 1):
        c["id"] = f"c{n}"
    return changes


def match_claims(claims, changes):
    results = []
    for claim in claims:
        cw, secs = words(claim["text"]), claim["sections_cited"]
        nums = set(numbers(claim["text"]))
        hits = []
        for c in changes:
            if c["kind"] == "renumbered":
                continue
            texts = " ".join(u["text"] for u in (c["old"], c["new"]) if u)
            titles = " ".join((u.get("section_title") or "") for u in (c["old"], c["new"]) if u)
            csecs = {u["section"] for u in (c["old"], c["new"]) if u and u["section"]}
            in_section = any(s == cs or cs.startswith(s + ".") or s.startswith(cs + ".") for s in secs for cs in csecs)
            shared = cw & (words(texts) | words(titles))
            shared_nums = nums & set(numbers(texts))
            score = (3 if in_section else 0) + len(shared) + 2 * len(shared_nums)
            if (in_section and (shared or shared_nums or not cw)) or len(shared) >= 2 or (shared and shared_nums):
                hits.append((score, c["id"]))
        hits.sort(reverse=True)
        results.append({**claim, "supported_by": [h[1] for h in hits[:8]]})
    claimed = {cid for r in results for cid in r["supported_by"]}
    for c in changes:
        c["listed_by"] = [r["text"] for r in results if c["id"] in r["supported_by"]]
    return results, claimed


def history_carryover(old_rh, new_rh):
    """Earlier entries must come through unchanged; the newer file adds one entry."""
    notes = []
    if not old_rh or not new_rh:
        return notes
    new_by_rev = {e["revision_value"]: e for e in new_rh["entries"] if e.get("revision_value")}
    for e in old_rh["entries"]:
        rev = e.get("revision_value")
        if not rev:
            continue
        n = new_by_rev.get(rev)
        if n is None:
            notes.append({"revision": rev, "issue": "entry of the older file is missing from the newer revision history"})
        elif px.squash(n.get("description", "")) != px.squash(e.get("description", "")):
            notes.append({"revision": rev, "issue": "description of an earlier entry was changed",
                          "old": e.get("description", ""), "new": n.get("description", "")})
        elif "date" in e and px.squash(n.get("date", "")) != px.squash(e.get("date", "")):
            notes.append({"revision": rev, "issue": "date of an earlier entry was changed",
                          "old": e.get("date", ""), "new": n.get("date", "")})
    old_revs = {e["revision_value"] for e in old_rh["entries"] if e.get("revision_value")}
    added = [r for r in new_by_rev if r not in old_revs]
    if len(added) != 1:
        notes.append({"revision": ", ".join(added) or "-", "issue": f"the newer revision history adds {len(added)} "
                      "entries to the older one (one is expected for one revision step)"})
    return notes


def decide_order(a, b, force):
    """Return (old, new, basis). The header revision decides."""
    ia, ib = a["identity"], b["identity"]
    ida, idb = ia["document_id"], ib["document_id"]
    if ida and idb and px.norm_doc_id(ida) != px.norm_doc_id(idb) and not force:
        sys.exit(f"These are two different documents ({ida} and {idb}); nothing to compare. "
                 "Pair each file with its own previous revision.")
    ha, hb = a["header"]["revision"], b["header"]["revision"]
    if ha and hb and px.rev_sort_key(ha) != px.rev_sort_key(hb):
        basis = f"page header: Rev {ha} and Rev {hb}"
        return (a, b, basis) if px.rev_sort_key(ha) < px.rev_sort_key(hb) else (b, a, basis)
    ra, rb = ia["revision"], ib["revision"]
    if ra and rb and px.rev_sort_key(ra) != px.rev_sort_key(rb) and not (ha and hb):
        basis = (f"a header shows no revision; decided from the {ia['revision_source']} (Rev {ra}) and the "
                 f"{ib['revision_source']} (Rev {rb}): confirm")
        return (a, b, basis) if px.rev_sort_key(ra) < px.rev_sort_key(rb) else (b, a, basis)
    if force:
        return a, b, "order forced by the user: the first file was taken as the older revision"
    if ha and hb:
        sys.exit(f"Both page headers show Rev {ha}: the newer file cannot be told from the header. "
                 "If one is a redraft of the same revision, ask the user which is newer and rerun with --force "
                 "(older file first).")
    sys.exit("No revision could be read from the headers, the revision histories or the file names. "
             "Ask the user which file is newer and rerun with --force (older file first).")


def to_markdown(d):
    L = [f"# {d['new']['document_id']}: Rev {d['old']['revision']} -> Rev {d['new']['revision']}", "",
         f"Older file: {d['old']['file']}  ", f"Newer file: {d['new']['file']}  ", f"Order decided by: {d['order_basis']}", ""]
    for w in d["warnings"]:
        L.append(f"> WARNING: {w}")
    L += ["", f"## Listed updates of the Rev {d['new']['revision']} entry", ""]
    for c in d["claims"]:
        sup = ", ".join(c["supported_by"]) or "**no difference found behind it**"
        L.append(f"- \"{c['text']}\" -> {sup}")
    L += ["", "## Changed, not listed (substantive differences with no listed update)", ""]
    by_id = {c["id"]: c for c in d["changes"]}
    for cid in d["changed_not_listed"]:
        L.append(fmt_change(by_id[cid]))
    L += ["", "## Every difference", ""]
    for c in d["changes"]:
        L.append(fmt_change(c))
    if d["history_carryover"]:
        L += ["", "## Earlier revision history entries", ""]
        for n in d["history_carryover"]:
            L.append(f"- Rev {n['revision']}: {n['issue']}" + (f" (was \"{n['old']}\", now \"{n['new']}\")" if "old" in n else ""))
    return "\n".join(L) + "\n"


def fmt_change(c):
    u = c["new"] or c["old"]
    head = f"- **{c['id']}** [{c['kind']}{', substantive' if c['substantive'] else ''}] §{u['section'] or '-'} " \
           f"{u.get('section_title') or ''} ({'; '.join(c['why'])})"
    lines = [head]
    if c["old"]:
        lines.append(f"    - old ({c['old']['block']}): {c['old']['text']}")
    if c["new"]:
        lines.append(f"    - new ({c['new']['block']}): {c['new']['text']}")
    if c.get("listed_by"):
        lines.append("    - listed by: " + "; ".join(f'"{t}"' for t in c["listed_by"]))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("extract_a")
    ap.add_argument("extract_b")
    ap.add_argument("--out", required=True)
    ap.add_argument("--force", action="store_true", help="take the first file as the older revision")
    a = ap.parse_args()
    ea = json.loads(Path(a.extract_a).read_text(encoding="utf-8"))
    eb = json.loads(Path(a.extract_b).read_text(encoding="utf-8"))
    old, new, basis = decide_order(ea, eb, a.force)
    warnings = []
    if old["format"] != "docx" or new["format"] != "docx":
        warnings.append("At least one file is not a .docx: its text was rebuilt from the pages, so line breaks "
                        "differ and some differences below are layout, not content. Read them before reporting.")
    changes = diff(units(old), units(new))
    rh = new.get("revision_history") or {}
    claims = rh.get("latest_entry_claims") or []
    if not claims:
        warnings.append("The newer file has no readable revision history entry: no listed update could be tested.")
    results, claimed = match_claims(claims, changes)
    admin_only = bool(claims) and all(ADMIN_RE.search(c["text"]) for c in claims)
    changed_not_listed = [c["id"] for c in changes if c["substantive"] and (c["id"] not in claimed or admin_only)]
    listed_not_found = [r["text"] for r in results if not r["supported_by"] and not ADMIN_RE.search(r["text"])]
    try:
        step = float(px.rev_major(new["identity"]["revision"])) - float(px.rev_major(old["identity"]["revision"]))
        if step > 1:
            warnings.append(f"The revisions are {int(step)} apart: a revision between them was not supplied, so "
                            "differences may belong to an entry other than the latest one.")
    except (TypeError, ValueError):
        pass

    def ident(e):
        return {"file": e["file_name"]["real_name"], "document_id": e["identity"]["document_id"],
                "title": e["identity"]["title"], "revision": e["identity"]["revision"],
                "header_revision": e["header"]["revision"]}
    d = {"schema": "per-doc-diff/1", "old": ident(old), "new": ident(new), "order_basis": basis,
         "new_extract": str(Path(a.extract_a if new is ea else a.extract_b).resolve()),
         "latest_entry": rh.get("latest_entry"), "claims": results,
         "administrative_only_claimed": admin_only, "listed_not_found": listed_not_found,
         "changed_not_listed": changed_not_listed, "changes": changes,
         "history_carryover": history_carryover(old.get("revision_history"), rh or None),
         "counts": {"differences": len(changes), "substantive": sum(c["substantive"] for c in changes)},
         "warnings": warnings}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "diff.json").write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "diff.md").write_text(to_markdown(d), encoding="utf-8")
    print(f"older: {d['old']['file']} (Rev {d['old']['revision']})   newer: {d['new']['file']} (Rev {d['new']['revision']})")
    print(f"order decided by: {basis}")
    print(f"{len(changes)} difference(s), {d['counts']['substantive']} substantive; "
          f"{len(results)} listed update(s); {len(listed_not_found)} listed but not found; "
          f"{len(changed_not_listed)} changed but not listed -> {out / 'diff.md'}")
    for w in warnings:
        print("WARNING:", w)


if __name__ == "__main__":
    main()
