"""Pure record -> HTML-fragment renderers for the homepage.

No file I/O here: every function takes plain dicts and returns a string, so the
whole rendering layer is unit-testable. tools/build.py does the reading and writing.
"""

from __future__ import annotations

from html import escape

GROUP_ORDER = ["2027", "2026", "2025", "2024", "~2023", "preprint"]
GROUP_LABELS = {
    "2027": "2027",
    "2026": "2026",
    "2025": "2025",
    "2024": "2024",
    "~2023": "~2023",
    "preprint": "Preprints &amp; Under Review",
}

# The page runs one continuous publication list: preprints and under-review work
# appear in the year they belong to rather than in a section of their own.
HOME_GROUP_MERGE = {"preprint": "2026"}

MARK_HTML = {"*": "<sup>*</sup>", "†": "<sup>&dagger;</sup>", "*†": "<sup>*&dagger;</sup>"}

OWNER = "Seungyoon Lee"


def _esc(text: str) -> str:
    return escape(text, quote=True)


def _venue_slug(venue: str) -> str:
    """First token of the venue, lowercased — drives the .venue-<x> border colour."""
    head = venue.split()[0].lower()
    return "".join(ch for ch in head if ch.isalnum())


def _mark(pub: dict, name: str) -> str:
    """Superscript for an author's mark. An unknown mark is an error, not a no-op.

    Silently returning "" here would drop a corresponding-author dagger with
    nothing to show for it — "†*" (the reversed order of a real key) is an easy
    typo to make and impossible to see in the rendered page.
    """
    mark = pub.get("marks", {}).get(name, "")
    if not mark:
        return ""
    try:
        return MARK_HTML[mark]
    except KeyError:
        raise ValueError(
            f"{pub.get('key')!r}/{name!r}: unknown author mark {mark!r}; "
            f"known marks are {sorted(MARK_HTML)}"
        ) from None


def render_authors(pub: dict) -> str:
    parts = []
    for name in pub["authors"]:
        label = _esc(name)
        if name == OWNER:
            label = f'<span class="author-me">{label}</span>'
        parts.append(label + _mark(pub, name))
    return ", ".join(parts)


def _render_links(links: list[dict], css_class: str = "publication-links") -> str:
    if not links:
        return ""
    buttons = []
    for link in links:
        buttons.append(
            '<a class="button is-small is-rounded" '
            f'href="{_esc(link["url"])}" target="_blank" rel="noopener">'
            f'<span class="icon is-small"><i class="{_esc(link["icon"])}"></i></span>'
            f'<span>{_esc(link["label"])}</span></a>'
        )
    return f'<div class="buttons {css_class}">' + "".join(buttons) + "</div>"


# Press coverage is always the same kind of link, so the data carries only the
# outlet and the URL and the icon is filled in here.
PRESS_ICON = "fas fa-newspaper"


def _render_points(points: list[str]) -> str:
    """Description bullets. Injected verbatim, like the other prose fields."""
    return "".join(f"<li>{point}</li>" for point in points)


def _press_links(press: list[dict]) -> list[dict]:
    """Press entries are ordinary links once the shared icon is filled in."""
    return [{"label": item["label"], "url": item["url"], "icon": PRESS_ICON} for item in press]


def render_publication(pub: dict) -> str:
    key = _esc(pub["key"])
    badges = "".join(f'<span class="award-badge">{_esc(b)}</span>' for b in pub.get("badges", []))
    links = _render_links(pub.get("links", []))
    return f"""
<div class="columns is-vcentered publication-block" id="{key}">
  <div class="column is-4">
    <div class="publication-image" data-teaser="images/pub/{key}.png">
      <img src="images/pub/{key}.png" alt="{_esc(pub['title'])} teaser" loading="lazy">
      <span class="teaser-zoom-hint"><i class="fas fa-expand"></i></span>
    </div>
  </div>
  <div class="column">
    <h3 class="publication-title">{_esc(pub['title'])}</h3>
    <p class="publication-authors">{render_authors(pub)}</p>
    <p class="publication-venue">
      <span class="venue-badge venue-{_venue_slug(pub['venue'])}">{_esc(pub['venue'])}</span>{badges}
    </p>
    {links}
  </div>
</div>
""".strip()


def _grouped(pubs: list[dict], merge: dict[str, str] | None = None) -> list[tuple[str, list[dict]]]:
    """Bucket publications into GROUP_ORDER, refusing to drop any record.

    Both publication renderers iterate GROUP_ORDER and filter, so a record
    whose `group` is not one of those values would simply never be emitted:
    build.py would exit 0 reporting success and the paper would be absent from
    every page. Fail loudly instead.
    """
    merge = merge or {}

    def group_of(pub: dict) -> str:
        return merge.get(pub["group"], pub["group"])

    buckets = [(group, [p for p in pubs if group_of(p) == group]) for group in GROUP_ORDER]
    emitted = sum(len(in_group) for _, in_group in buckets)
    if emitted != len(pubs):
        known = set(GROUP_ORDER)
        orphans = sorted({str(p.get("key")) for p in pubs if group_of(p) not in known})
        raise ValueError(
            f"publication(s) {orphans} have a group that is not renderable; "
            f"valid groups are {GROUP_ORDER} — add the new group to GROUP_ORDER "
            f"and GROUP_LABELS in tools/render.py"
        )
    return [(group, in_group) for group, in_group in buckets if in_group]


def render_publications(pubs: list[dict]) -> str:
    blocks = []
    for group, in_group in _grouped(pubs, merge=HOME_GROUP_MERGE):
        blocks.append(f'<h3 class="title is-5 year-header">{GROUP_LABELS[group]}</h3>')
        blocks.extend(render_publication(p) for p in in_group)
    return "\n".join(blocks)


def render_news(news: list[dict], visible: int = 8) -> str:
    items = []
    for index, entry in enumerate(news):
        hidden = "" if index < visible else " is-hidden-news"
        items.append(
            f'<li class="news-item{hidden}"><b>{_esc(entry["date"])}</b>: {entry["html"]}</li>'
        )
    return "\n".join(items)


def render_projects(projects: list[dict]) -> str:
    entries = []
    for project in projects:
        links = _render_links(
            project.get("links", []) + _press_links(project.get("press", [])),
            css_class="project-links",
        )
        entries.append(
            f"""
<div class="experience-entry project-card" id="{_esc(project['key'])}">
  <div class="experience-date">{project['period']}</div>
  <div class="experience-main">
    <div class="experience-title">
      <span class="project-mark">{_esc(project['name'])}</span>
      <span class="project-tagline">&mdash; {project['tagline']}</span>
    </div>
    <div class="experience-desc"><span class="role-pill">{_esc(project['role'])}</span>{project['org']}</div>
    <ul class="experience-desc project-points">{_render_points(project['desc'])}</ul>
    {links}
  </div>
</div>
""".strip()
        )
    return "\n".join(entries)


def render_awards(awards: list[dict]) -> str:
    entries = []
    for award in awards:
        detail = award["detail"]
        if award.get("detail_url"):
            detail = (
                f'<a href="{_esc(award["detail_url"])}" target="_blank" rel="noopener">{detail}</a>'
            )
        entries.append(
            f"""
<div class="experience-entry">
  <div class="experience-main">
    <div class="experience-title">{_esc(award['name'])}</div>
    <div class="experience-desc">{award['venue']}</div>
    <div class="experience-desc">{detail}</div>
  </div>
  <div class="experience-date">{_esc(award['date'])}</div>
</div>
""".strip()
        )
    return "\n".join(entries)
