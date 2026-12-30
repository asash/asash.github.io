#!/usr/bin/env python3
"""Render papers.json into static publication lists in index.html.

Every paper appears in the full list. A paper also appears in "Selected papers"
when it has "selected": <position>. More optional fields are used there:
"summary" (a sentence or two) and "figure" (path to an SVG drawing).
"topic" and "short" (a short name) add the paper to the index above the drawings.
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "index.html"
PAPERS = ROOT / "papers.json"
INDENT = "      "
MAX_SELECTED_AUTHORS = 5

SELECTED_MARKER = re.compile(
    r"(<!-- publications:selected:start -->).*?(<!-- publications:selected:end -->)", re.S
)
TOPICS_MARKER = re.compile(
    r"(<!-- publications:topics:start -->).*?(<!-- publications:topics:end -->)", re.S
)
ALL_MARKER = re.compile(
    r"(<!-- publications:all:start -->).*?(<!-- publications:all:end -->)", re.S
)


def esc(value):
    return html.escape(str(value), quote=True)


def title_of(paper):
    return esc(paper.get("title", "").strip())


def linked_title(paper):
    links = paper.get("links", [])
    if not links:
        return title_of(paper)
    return f'<a href="{esc(links[0]["url"])}">{title_of(paper)}</a>'


def venue_of(paper):
    year = paper.get("year")
    return esc(" ".join(str(x) for x in (paper.get("venue"), year) if x))


def render_authors(paper, limit=None):
    authors = paper.get("authors", [])
    # Never shorten the list to hide a single name.
    shown = authors if limit is None or len(authors) <= limit + 1 else authors[:limit]
    names = ", ".join(f"<b>{esc(a)}</b>" if "Petrov" in a else esc(a) for a in shown)
    hidden = len(authors) - len(shown)
    return names + (f" and {hidden} others" if hidden else "")


def render_links(paper):
    return " ".join(
        f'<a href="{esc(link["url"])}">{esc(link["name"])}</a>'
        for link in paper.get("links", [])
    )


def render_tags(paper):
    return "".join(f' <em class="tag">{esc(award)}</em>' for award in paper.get("awards", []))


def render_figure(paper):
    if not paper.get("figure"):
        return ""
    source = (ROOT / paper["figure"]).read_text(encoding="utf-8")
    label = re.search(r'aria-label="([^"]*)"', source)
    alt = html.unescape(label.group(1)) if label else paper.get("title", "")
    image = (f'<img src="{esc(paper["figure"])}" alt="{esc(alt)}" '
             'width="480" height="340">')
    links = paper.get("links", [])
    if not links:
        return f'<div class="figure">{image}</div>'
    return f'<a class="figure" href="{esc(links[0]["url"])}">{image}</a>'


def selected_papers(papers):
    return sorted((p for p in papers if p.get("selected")), key=lambda p: p["selected"])


def in_index(paper):
    return bool(paper.get("topic") and paper.get("short"))


def anchor_of(paper):
    return "paper-" + re.sub(r"[^a-z0-9]+", "-", paper["short"].lower()).strip("-")


def render_topics(papers):
    topics = {}
    for paper in filter(in_index, selected_papers(papers)):
        topics.setdefault(paper["topic"], []).append(
            f'<a target="_self" href="#{anchor_of(paper)}">{esc(paper["short"])}</a>'
        )
    return f"\n{INDENT}".join(
        f"<div><dt>{esc(topic)}</dt><dd>{' '.join(links)}</dd></div>"
        for topic, links in topics.items()
    )


def render_selected(papers):
    items = []
    for paper in selected_papers(papers):
        anchor = f' id="{anchor_of(paper)}"' if in_index(paper) else ""
        summary = f'<p>{esc(paper["summary"])}</p>' if paper.get("summary") else ""
        items.append(
            f"<li{anchor}>{render_figure(paper)}"
            f'<div><span class="venue">{venue_of(paper)}{render_tags(paper)}</span>'
            f"<h3>{linked_title(paper)}</h3>{summary}"
            f"<small>{render_authors(paper, MAX_SELECTED_AUTHORS)}</small>"
            f'<p class="links">{render_links(paper)}</p></div></li>'
        )
    return f"\n{INDENT}".join(items)


def render_all(papers):
    by_year = {}
    for paper in papers:
        by_year.setdefault(paper.get("year"), []).append(paper)
    lines = []
    for year in sorted(by_year, key=lambda y: (-1 if y is None else -int(y))):
        label = "Undated" if year is None else str(year)
        lines.append(f'<section class="year"><h3>{esc(label)}</h3><ul class="columns">')
        for paper in by_year[year]:
            lines.append(
                f"  <li><h4>{linked_title(paper)}</h4>"
                f"<small>{venue_of(paper)}. {render_authors(paper)}</small>"
                f'<p class="links">{render_links(paper)}{render_tags(paper)}</p></li>'
            )
        lines.append("</ul></section>")
    return f"\n{INDENT}".join(lines)


def inject(source, pattern, content):
    def replace(match):
        return f"{match.group(1)}\n{INDENT}{content}\n{INDENT}{match.group(2)}"

    result, count = pattern.subn(replace, source, count=1)
    if count != 1:
        raise SystemExit(f"Missing marker: {pattern.pattern}")
    return result


def main():
    papers = json.loads(PAPERS.read_text(encoding="utf-8"))
    source = INDEX.read_text(encoding="utf-8")
    source = inject(source, TOPICS_MARKER, render_topics(papers))
    source = inject(source, SELECTED_MARKER, render_selected(papers))
    source = inject(source, ALL_MARKER, render_all(papers))
    INDEX.write_text(source, encoding="utf-8")


if __name__ == "__main__":
    main()
