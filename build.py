#!/usr/bin/env python3
"""Render papers.json into static publication lists in index.html."""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "index.html"
PAPERS = ROOT / "papers.json"

SELECTED_MARKER = re.compile(
    r"(<!-- publications:selected:start -->).*?(<!-- publications:selected:end -->)", re.S
)
ALL_MARKER = re.compile(
    r"(<!-- publications:all:start -->).*?(<!-- publications:all:end -->)", re.S
)


def venue_parts(paper):
    venue = (paper.get("venue") or "").strip()
    match = re.match(r"^(.+?) \((.+ workshop)\)$", venue)
    main = match.group(1) if match else venue
    year = paper.get("year")
    suffix = f" '{str(year)[2:]}" if year is not None else ""
    return main + suffix, (match.group(2) if match else None)


def esc(value):
    return html.escape(str(value), quote=False)


def render_paper(paper):
    main, workshop = venue_parts(paper)
    badges = ['<span class="badge venue-badge"><span class="venue-main">'
              f'{esc(main)}</span>']
    if workshop:
        badges.append(f'<span class="venue-workshop">{esc(workshop)}</span>')
    badges.append("</span>")
    for award in paper.get("awards", []):
        badges.append(f'<span class="badge award-badge">{esc(award)}</span>')

    links = "".join(
        f'<a href="{html.escape(link["url"], quote=True)}" target="_blank" '
        f'rel="noopener noreferrer" class="styled-link">{esc(link["name"])}</a>'
        for link in paper.get("links", [])
    )
    authors = esc(", ".join(paper.get("authors", [])))
    title = esc(paper.get("title", "").strip())

    return (
        '<li class="paper-item">'
        f'<div class="badge-container">{"".join(badges)}</div>'
        '<div class="title-authors-wrapper">'
        f'<div class="paper-title">{title}</div>'
        f'<div class="authors-links-wrapper"><span>{authors}</span>{links}</div>'
        "</div></li>"
    )


def render_selected(papers):
    items = [render_paper(p) for p in papers if p.get("selected")]
    return "\n                ".join(items)


def render_all(papers):
    by_year = {}
    for paper in papers:
        by_year.setdefault(paper.get("year"), []).append(paper)
    items = []
    for year in sorted(by_year, key=lambda y: (-1 if y is None else -int(y))):
        label = "Undated" if year is None else str(year)
        items.append(f'<li class="year-heading"><h3>{esc(label)}</h3></li>')
        items.extend(render_paper(p) for p in by_year[year])
    return "\n                ".join(items)


def inject(source, pattern, content, indent=""):
    def replace(match):
        return f"{match.group(1)}\n{indent}{content}\n{indent}{match.group(2)}"

    result, count = pattern.subn(replace, source, count=1)
    if count != 1:
        raise SystemExit(f"Missing marker: {pattern.pattern}")
    return result


def main():
    papers = json.loads(PAPERS.read_text(encoding="utf-8"))
    source = INDEX.read_text(encoding="utf-8")
    source = inject(source, SELECTED_MARKER, render_selected(papers), "                ")
    source = inject(source, ALL_MARKER, render_all(papers), "                ")
    INDEX.write_text(source, encoding="utf-8")


if __name__ == "__main__":
    main()
