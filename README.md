# Seungyoon Lee (이승윤) — Personal Academic Website

**[dltmddbs100.github.io](https://dltmddbs100.github.io/)**

NLP Researcher & Integrated M.S./Ph.D. Student at Korea University (NLP & AI Lab) (고려대학교)

## About

Personal academic website featuring publications, research projects, news, and a downloadable CV.
Research interests: large language models — cross-lingual transfer, policy optimization,
information retrieval, and retrieval-augmented generation.

## Links

- **Homepage (CV):** [dltmddbs100.github.io](https://dltmddbs100.github.io/)
- **Google Scholar:** [Profile](https://scholar.google.com/citations?user=WhlpvbkAAAAJ&hl=en)
- **GitHub:** [dltmddbs100](https://github.com/dltmddbs100)
- **LinkedIn:** [Profile](https://www.linkedin.com/in/seungyoon-lee-a220a419b/)

## License

**All Rights Reserved — Copyright (c) 2026 Seungyoon Lee (이승윤)**

This repository and all its contents, including but not limited to HTML, CSS, JavaScript,
images, and design assets, are the intellectual property of Seungyoon Lee.

Unauthorized copying, modification, distribution, or use of any part of this repository is
strictly prohibited without prior written permission from the copyright holder.

See [LICENSE](LICENSE) for full details.

## Contact

For inquiries: dltmddbs100@korea.ac.kr

---

## Maintaining the site

Static HTML — GitHub Pages serves the committed files as they are. The scripts under
`tools/` exist only to make editing easier.

| Path | What it is |
|---|---|
| `index.html` | The page. Hand-written shell; the News / Publications / Project / Honors regions are generated. |
| `tools/data/*.json` | The content. Edit these, not the HTML. |
| `tools/build.py` | Renders the JSON into the `<!-- BEGIN:x -->` … `<!-- END:x -->` regions. |
| `tools/make_thumbs.py` | Builds `images/pub/<key>.png` from paper PDFs. |
| `tools/check_links.py` | Checks every outbound link. Needs network. |
| `tools/fetch_vendor.sh` | Re-downloads the vendored Bulma / FontAwesome / Academicons assets. |

Anything between `<!-- BEGIN:x -->` and `<!-- END:x -->` is overwritten by `tools/build.py`.

Serving the site needs nothing installed. The scripts need:

```bash
pip install -r requirements.txt        # Pillow, pytest, requests
sudo apt install poppler-utils         # provides pdftoppm, used by make_thumbs.py
```

### Adding a publication

Add a record to `tools/data/publications.json`:

```json
{
  "key": "my-paper",
  "title": "My Paper Title",
  "authors": ["Seungyoon Lee", "Heuiseok Lim"],
  "marks": {"Heuiseok Lim": "†"},
  "venue": "ACL 2027",
  "group": "2027",
  "badges": ["Oral"],
  "links": [{"label": "PDF", "url": "https://...", "icon": "fas fa-file-pdf"}],
  "pdf_url": "https://.../paper.pdf"
}
```

`key` must be unique — it becomes the anchor (`index.html#my-paper`) and the thumbnail
filename. If the year group is new, add it to `GROUP_ORDER` and `GROUP_LABELS` in
`tools/render.py`. If the venue's first word is new, add a `.venue-<word>` colour rule to
`css/index.css` — a test enforces this. Then:

```bash
python3 tools/make_thumbs.py
python3 tools/build.py
python3 -m pytest -q
```

If the thumbnail crop is wrong, add an override to `tools/data/thumb_overrides.json` —
`box` is `[x0, y0, x1, y1]` in fractional page coordinates, origin top-left — and
regenerate that one paper with `python3 tools/make_thumbs.py --force my-paper`. Or just
drop your own 800×600 PNG at `images/pub/my-paper.png`.

### Adding a news item

Prepend to `tools/data/news.json`, then `python3 tools/build.py`. The first 8 entries show
by default; the rest sit behind "Show All News".

> **The existing months are estimates.** They were inferred from each conference's usual
> notification window, not from records. Worth a pass to confirm them.

The `html` field is injected verbatim, so it must already be valid HTML — write `&amp;`
for a literal ampersand, including inside `href` values. A test enforces this.

### Other edits

- **Profile photo:** overwrite `images/profile.jpg` with a square image (440×440 or
  larger). `.portrait` renders it as a circle with `object-fit: cover`, so a non-square
  source gets centre-cropped — crop it yourself if the subject is off-centre.
- **CV PDF:** overwrite `CV.pdf` at the repo root.
- **Favicon:** replace `images/icons-libra.png` and re-run `python3 tools/make_favicon.py`;
  it regenerates `favicon.png`, `favicon.ico` and `apple-touch-icon.png` together. Bump the
  `?v=` on the three `<link rel="icon">` tags in `index.html` — browsers cache a favicon
  past a plain reload.

### Checks

```bash
python3 -m pytest -q          # data + HTML validation, no network
python3 tools/check_links.py  # outbound link check, needs network
python3 -m http.server 8765   # preview at http://localhost:8765/
```

The pytest suite lives in the maintainer's working copy and is not published.

### Publishing

The repository must be named `dltmddbs100.github.io` for GitHub Pages to serve it at the
root domain with no extra configuration.

```bash
gh repo create dltmddbs100/dltmddbs100.github.io --public --source=. --push
```

Or, if the repository already exists:

```bash
git remote add origin https://github.com/dltmddbs100/dltmddbs100.github.io.git
git push -u origin main
```

The site goes live at https://dltmddbs100.github.io/ about a minute after the first push.
