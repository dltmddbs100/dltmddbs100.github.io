#!/usr/bin/env python3
"""Render the JSON content files into the marker-delimited regions of the HTML pages.

The committed HTML is always complete — this script only refreshes generated regions,
so the site never needs a build step to be served.

Usage:
    python3 tools/build.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "tools" / "data"

sys.path.insert(0, str(ROOT / "tools"))

import render  # noqa: E402


def replace_region(text: str, name: str, body: str) -> str:
    """Replace the content between <!-- BEGIN:name --> and <!-- END:name -->."""
    begin = f"<!-- BEGIN:{name} -->"
    end = f"<!-- END:{name} -->"
    pattern = re.compile(re.escape(begin) + r".*?" + re.escape(end), re.DOTALL)
    match = pattern.search(text)
    if match is None:
        raise ValueError(f"region {name!r} not found (looked for {begin} ... {end})")
    # Splice manually rather than re.sub: a body containing backslash escapes such as
    # \1 or \g<0> would otherwise be interpreted as replacement-template syntax.
    replacement = f"{begin}\n{body}\n{end}"
    return text[: match.start()] + replacement + text[match.end() :]


def load(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def main() -> None:
    pubs = load("publications.json")
    news = load("news.json")
    projects = load("projects.json")
    awards = load("awards.json")

    index_path = ROOT / "index.html"
    index = index_path.read_text(encoding="utf-8")
    index = replace_region(index, "news", render.render_news(news, visible=8))
    index = replace_region(index, "projects", render.render_projects(projects))
    index = replace_region(index, "publications", render.render_publications(pubs))
    index = replace_region(index, "awards", render.render_awards(awards))
    index_path.write_text(index, encoding="utf-8")
    print(f"wrote {index_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
