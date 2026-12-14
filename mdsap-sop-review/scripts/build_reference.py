#!/usr/bin/env python3
"""Rebuild the MDSAP Audit Approach reference files from the published PDF.

Run this when MDSAP publishes a new revision of MDSAP AU P0002 so the reviewer
works from the current text rather than from memory:

    python3 build_reference.py <MDSAP_AU_P0002.pdf> [--out ../references]

Needs `pdftotext` (poppler-utils). Writes one markdown file per chapter, the
annexes, the summary of changes, and task-index.md (every task with its clause
and regulation references).
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

SUBHEADS = {
    "Clause and Regulation",
    "Additional country-specific requirements",
    "Country-specific requirements",
    "Country specific requirements",
    "Assessing conformity",
    "Links",
}
CHAPTER_RE = re.compile(r"^Chapter (\d+) - (.+)$")
ANNEX_RE = re.compile(r"^Annex (\d+) [–-] (.+)$")
TASK_RE = re.compile(r"^Task (\d+) [–-] (.+)$")
STATEMENT_RE = re.compile(r"^(Verify|Confirm|Determine|Review|Ensure|Select|Evaluate|Identify|Assess)\b")
BULLET_RE = re.compile(r"^\s*[-•▪]\s+(.*)$")


def pdf_pages(pdf):
    text = subprocess.run(
        ["pdftotext", "-layout", str(pdf), "-"], check=True, capture_output=True
    ).stdout.decode("utf-8", "replace")
    pages = []
    for page in text.split("\f"):
        lines = page.rstrip().split("\n")
        # the last non-empty line of a page is the printed page number
        if lines and re.fullmatch(r"\s*\d{1,3}\s*", lines[-1]):
            lines.pop()
        pages.append(lines)
    return pages


def split_parts(pages):
    """Split into (kind, number, title, lines). Headings start a page."""
    parts, cur = [], None
    body_started = False
    for lines in pages:
        first = next((l for l in lines if l.strip()), "")
        m_ch, m_an = CHAPTER_RE.match(first), ANNEX_RE.match(first)
        if first.strip() == "Foreword":
            body_started = True
            cur = ["front", 0, "Foreword and Overview", []]
            parts.append(cur)
        elif body_started and m_ch:
            cur = ["chapter", int(m_ch.group(1)), m_ch.group(2).strip(), []]
            parts.append(cur)
        elif body_started and m_an and (cur is None or cur[0] != "changes"):
            cur = ["annex", int(m_an.group(1)), m_an.group(2).strip(), []]
            parts.append(cur)
        elif body_started and first.strip().startswith("Summary of Changes"):
            cur = ["changes", 0, "Summary of Changes from Prior Revisions", []]
            parts.append(cur)
        if cur is not None:
            cur[3].extend(lines)
            cur[3].append("")
    return parts


def to_markdown(kind, num, title, lines, doc_id):
    """Chapters become headed markdown. The words are the PDF's own."""
    out, tasks, task = [], [], None
    section = None
    i = 0
    if kind == "chapter":
        out.append(f"# Chapter {num} - {title}")
        i = next(k for k, l in enumerate(lines) if CHAPTER_RE.match(l)) + 1
    elif kind == "front":
        out.append("# Foreword and Overview")
    out.append("")
    out.append(f"> Source: {doc_id}. Text extracted from the published PDF, not paraphrased.")
    out.append("")
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        m = TASK_RE.match(line) if kind == "chapter" else None
        if m:
            t_title = m.group(2).strip()
            # a long title wraps onto unindented lines; the task statement
            # that follows is indented, or (at a page start) opens with a verb
            while (len(lines[i]) > 75 and i + 1 < len(lines) and lines[i + 1].strip()
                   and not lines[i + 1].startswith(" ")
                   and not STATEMENT_RE.match(lines[i + 1])
                   and not lines[i + 1].rstrip().endswith(".")
                   and lines[i + 1].strip() not in SUBHEADS):
                i += 1
                t_title += " " + lines[i].strip()
            task = {"n": int(m.group(1)), "title": t_title, "refs": [], "extra": []}
            tasks.append(task)
            section = "statement"
            out += ["", f"## Task {task['n']} – {t_title}", ""]
        elif kind == "chapter" and s in SUBHEADS:
            section = s
            out += ["", f"### {s}", ""]
        else:
            b = BULLET_RE.match(line)
            out.append(f"- {b.group(1)}" if b else s)
            if task is not None and s:
                if section == "Clause and Regulation":
                    task["refs"].append(s)
                elif section and "ountry" in section:
                    task["extra"].append(s)
        i += 1
    # collapse runs of blank lines
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"
    return text, tasks


def raw_block(kind, num, title, lines, doc_id):
    """Annexes hold tables: keep the page layout so columns stay aligned."""
    head = f"Annex {num} - {title}" if kind == "annex" else title
    body = "\n".join(l.rstrip() for l in lines)
    body = re.sub(r"\n{4,}", "\n\n\n", body).strip("\n")
    return (f"# {head}\n\n> Source: {doc_id}. Layout kept as printed so that "
            f"table columns stay aligned.\n\n```text\n{body}\n```\n")


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:50]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pdf")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "references"))
    a = ap.parse_args()

    pages = pdf_pages(a.pdf)
    front = " ".join(" ".join(p) for p in pages[:2])
    m_id = re.search(r"MDSAP AU P\d{4}\.\d{3}", front)
    m_date = re.search(r"\d{4}-\d{2}-\d{2}", front)
    doc_id = (f"{m_id.group(0) if m_id else 'MDSAP AU P0002'} MDSAP Audit Approach"
              f"{', revision date ' + m_date.group(0) if m_date else ''}")

    out = Path(a.out) / "audit-approach"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.md"):
        old.unlink()

    index = [f"# MDSAP task index\n\n> Source: {doc_id}. Generated by "
             "`scripts/build_reference.py`; do not edit by hand.\n\n"
             "One row per audit task. Open the chapter file for the task's full text "
             "(country-specific requirements and \"Assessing conformity\") before "
             "writing a finding against it.\n"]
    n_tasks = 0
    for kind, num, title, lines in split_parts(pages):
        if kind in ("chapter", "front"):
            name = f"chapter-{num}-{slug(title)}.md" if kind == "chapter" else "00-foreword-and-overview.md"
            text, tasks = to_markdown(kind, num, title, lines, doc_id)
        else:
            name = f"annex-{num}-{slug(title)}.md" if kind == "annex" else "summary-of-changes.md"
            text, tasks = raw_block(kind, num, title, lines, doc_id), []
        (out / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} lines, {len(tasks)} tasks")
        if tasks:
            index.append(f"\n## Chapter {num} - {title}\n\nFile: `audit-approach/{name}`\n\n"
                         "| Task | Title | Clause and regulation | Additional country-specific |\n|---|---|---|---|")
            for t in tasks:
                refs = " ".join(t["refs"]).replace("|", "/")
                extra = " ".join(t["extra"]).replace("|", "/")
                extra = "None" if extra == "None" else ("Yes - see chapter file" if extra else "See chapter file")
                index.append(f"| {num}.{t['n']} | {t['title']} | {refs} | {extra} |")
                n_tasks += 1
    (Path(a.out) / "task-index.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    print(f"task-index.md: {n_tasks} tasks")
    if n_tasks == 0:
        sys.exit("No tasks found: the PDF layout has changed, update the patterns.")


if __name__ == "__main__":
    main()
