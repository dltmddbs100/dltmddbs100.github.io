#!/usr/bin/env bash
# Downloads third-party CSS/fonts into the repo so the site has no CDN dependency.
# Idempotent: re-running overwrites the same files.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mkdir -p css webfonts fonts tools/cache

BULMA_VER="0.9.4"
FA_VER="6.5.2"
AI_VER="1.9.5"

echo "==> Bulma ${BULMA_VER}"
curl -fsSL "https://cdn.jsdelivr.net/npm/bulma@${BULMA_VER}/css/bulma.min.css" \
  -o css/bulma.min.css

echo "==> FontAwesome ${FA_VER}"
curl -fsSL "https://cdn.jsdelivr.net/npm/@fortawesome/fontawesome-free@${FA_VER}/css/all.min.css" \
  -o css/fontawesome.all.min.css
for f in fa-brands-400 fa-regular-400 fa-solid-900 fa-v4compatibility; do
  for ext in woff2 ttf; do
    curl -fsSL "https://cdn.jsdelivr.net/npm/@fortawesome/fontawesome-free@${FA_VER}/webfonts/${f}.${ext}" \
      -o "webfonts/${f}.${ext}" || echo "   (skip ${f}.${ext})"
  done
done

echo "==> Academicons ${AI_VER}"
curl -fsSL "https://cdn.jsdelivr.net/npm/academicons@${AI_VER}/css/academicons.min.css" \
  -o css/academicons.min.css
for ext in woff ttf eot svg; do
  curl -fsSL "https://cdn.jsdelivr.net/npm/academicons@${AI_VER}/fonts/academicons.${ext}" \
    -o "fonts/academicons.${ext}" || echo "   (skip academicons.${ext})"
done

# Both stylesheets ship repo-relative font URLs (../webfonts/, ../fonts/), which is
# already what we want. Verify rather than rewrite, so a CDN URL cannot slip through.
echo "==> Verifying no CDN references remain"
for f in css/bulma.min.css css/fontawesome.all.min.css css/academicons.min.css; do
  if grep -q "cdn.jsdelivr.net\|use.fontawesome.com" "$f"; then
    echo "   !! $f still references a CDN" >&2
    exit 1
  fi
done

# Refreshing CV.pdf is a convenience, not part of vendoring. Override the source with
# CV_SOURCE=/path/to/cv.pdf; if it is not there, say so and carry on rather than aborting
# a run that has already rewritten css/ and webfonts/.
CV_SOURCE="${CV_SOURCE:-$HOME/CV_update/Seungyoon_Lee_CV.pdf}"

echo "==> CV.pdf"
if [ -f "$CV_SOURCE" ]; then
  cp -f "$CV_SOURCE" CV.pdf
  echo "   copied from $CV_SOURCE"
else
  echo "   source not found at $CV_SOURCE — leaving the committed CV.pdf alone."
  echo "   (set CV_SOURCE=/path/to/cv.pdf to refresh it)"
fi

echo "Done."
