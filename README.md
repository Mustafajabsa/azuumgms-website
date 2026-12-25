# Azuum GMS website

Bilingual (English / Arabic) marketing website for Azuum GMS, the garage management system. English is served at the site root; Arabic is served under `/ar/` as its own indexable set of URLs (`https://azuum.cloud/modules` vs `https://azuum.cloud/ar/modules`), each with its own `<title>`/description and `hreflang` alternates.

Every page is served at a clean, extensionless URL. The files on disk under `docs/` still end in `.html` (e.g. `docs/modules.html`) — Caddy serves `/modules` from that file and 301-redirects a direct `/modules.html` request to `/modules`. `build.py` always writes extensionless internal links (nav, footer, canonical, hreflang, OG, JSON-LD, sitemap); never hand-write a `.html` link in `src/`.

## Pages

| Page | English | Arabic |
|---|---|---|
| Home | `/` | `/ar/` |
| Modules | `/modules` | `/ar/modules` |
| Workshop and job cards | `/workshop` | `/ar/workshop` |
| Staff app, customer app and white labeling | `/apps` | `/ar/apps` |
| Onboarding steps | `/onboarding` | `/ar/onboarding` |
| Finance and reports | `/finance` | `/ar/finance` |
| Roles and security | `/security` | `/ar/security` |
| Packages | `/packages` | `/ar/packages` |
| ZATCA e-invoicing (Phase 2) | `/zatca` | `/ar/zatca` |
| How to log in | `/login` | `/ar/login` |
| Contact / book a demo | `/contact` | `/ar/contact` |
| Terms of service | `/terms` | `/ar/terms` |
| Privacy policy | `/privacy` | `/ar/privacy` |
| Cookies policy | `/cookies` | `/ar/cookies` |
| Refunds and cancellation (draft) | `/refunds` | `/ar/refunds` |
| Not-found page | `/404.html` (bilingual, served for both) | — |

## Structure: `src/` → `build.py` → `docs/`

**Only `src/` and `scripts/` are edited by hand.** `docs/` is fully generated and committed to the repo, so the server only ever needs `git pull` — there is no build step on the Droplet.

- `src/*.html`: one bilingual source file per page, with English (`.i-en`) and Arabic (`.i-ar`) content side by side (the same convention the site has always used), plus `data-ar-src`/`data-ar`/`data-ph-ar` attributes for images, alt text, aria-labels and placeholders. `src/404.html` is the one page that stays bilingual in its built form too.
- `src/seo-ar.json`: the Arabic `<title>`/meta-description for every page (English titles/descriptions live directly in each page's `<head>`, unchanged by the build).
- `src/site.css`, `src/site.js`, `src/boot.js`: shared stylesheet and scripts, copied byte-for-byte into `docs/` by the build (they don't need a language split; `root.lang` on the static page already tells them which language they're running on).
- `scripts/build.py`: reads every `src/*.html` and, for each one, writes **two** files: `docs/<page>.html` (English only: `.i-ar` content removed, `lang="en" dir="ltr"`, internal links rewritten root-absolute and extensionless, e.g. `/modules`) and `docs/ar/<page>.html` (Arabic only: `.i-en` removed, `lang="ar" dir="rtl"`, images/alt/placeholders/options swapped to their `data-ar-*` values, internal links rewritten to `/ar/...`, also extensionless). It also writes `docs/sitemap.xml` (both languages, with `hreflang` alternates, also extensionless `<loc>` URLs) and, as its last step, runs `scripts/version-assets.py`.
- `scripts/version-assets.py`: content-hash (`?v=...`) cache-busting for every css/js/font/image/video reference across `docs/*.html`, `docs/ar/*.html` and `site.css`. Normally only `build.py` calls this; run it by hand only if you edit an asset without re-running the full build.
- `scripts/check-links.py`: checks every `href`/`src`/`poster` in `docs/` resolves to a real file, understanding the site's clean URLs (an extensionless internal path like `/about` is checked against `docs/about.html`; a path with a file extension, like a CSS/JS/image/the PDF download, is checked directly). Run it after every build.
- `docs/img/`, `docs/video/`, `docs/fonts/`, favicons: static binary assets, shared by both languages, not language-split and not touched by the build beyond versioning.
- `src/downloads/`: downloadable files (e.g. PDFs) linked from a page. `build.py` copies every file in it to `docs/downloads/` on each build; link to one with a plain root-absolute `href="downloads/<file>"` in the matching `src/*.html` (no language split, no `?v=` versioning — edit the file's name if its content changes).
- `docs/robots.txt`, `docs/og-image.png`: unaffected by the language split.

To change anything about a page: edit the matching file in `src/`, then run:

```
python scripts/build.py
python scripts/check-links.py
```

and commit the resulting diff under `docs/`. Never hand-edit a file under `docs/` — the next build will overwrite it.

### How the language split works

- The `<bdi>`/`.i-en`/`.i-ar` convention is unchanged in `src/`; `build.py` just deletes whichever language's spans don't belong in a given output file, rather than relying on JS/CSS to hide them at runtime.
- The language-switch control becomes a plain link to the same page's other-language URL (no JS text swap, no automatic redirect based on a stored preference) — clicking it only records the choice in `localStorage` for a future visit's highlighted state.
- The contact form already read `document.documentElement.lang` to decide which language to send; since that's now static per page, no change was needed there.

### ZATCA status switch

`src/site-config.json` holds one setting, `zatca_status`, which is either `"testing"` or `"available"`. It drives every `{{ZATCA_STATUS_LINE}}`, `{{ZATCA_BADGE}}`, `{{ZATCA_CTA}}` and `{{ZATCA_CARD_DESC}}` token in `src/index.html`, `src/about.html`, `src/faq.html` and `src/zatca.html` — `build.py`'s `ZATCA_COPY` dict holds the EN/AR wording for each status, and `apply_zatca_tokens()` substitutes it into every page after it's built. To flip the wording everywhere at once (e.g. once the ZATCA Phase 2 integration finishes Simulation testing and goes live), change `zatca_status` to `"available"` and rebuild — no page needs hand-editing. Never add ZATCA wording to a page directly; add a `{{ZATCA_*}}` token and a key in `ZATCA_COPY` instead, so the switch keeps covering every mention.

## Hosting

The live site is served from `docs/` by Caddy on the same Droplet that hosts the AzuumGMS API, at `https://azuum.cloud` (the `www` subdomain redirects to the apex domain). Every page's canonical form is its clean, extensionless URL (`/about`, served from `docs/about.html`); Caddy 301-redirects a direct `.html` request to that clean URL. Caddy falls back to `/404.html` for missing pages, and attaches a Content-Security-Policy header to every response:

```
default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self' https://api.azuum.cloud
```

That policy is why every page loads a single external script (`boot.js`), has no inline `<script>` tags or `on*` attributes, and self-hosts its fonts.

To deploy a change: push to `main`, then on the Droplet run `git pull` inside the site's working copy (Caddy serves the checked-out `docs/` folder directly — no build step, no restart needed).

## Running locally

From the repo root:

```
python -m http.server -d docs 8000
```

Then open `http://localhost:8000` for English and `http://localhost:8000/ar/` for Arabic. The contact form will fail locally (`https://api.azuum.cloud` only resolves against the live server and the browser will show a CORS/connection error) — that's expected; check the Network tab to confirm the request shape instead.

`docs/` is what's served, but it's generated — to try a change, edit the matching file under `src/`, run `python scripts/build.py`, then reload.

## Asset versioning

Every CSS/JS/font/image/video URL carries a `?v=<content hash>` query string so that assets can be cached for a year (`immutable`) while still busting the cache the moment a file's bytes change. This runs automatically as the last step of `python scripts/build.py`; run it by hand only if you've changed an asset without touching `src/*.html`:

```
python scripts/version-assets.py
```

It hashes every asset under `docs/` and rewrites the `?v=...` on every reference to it across `docs/*.html`, `docs/ar/*.html` and `site.css`. Stdlib only, safe to re-run (it's idempotent if nothing changed).

## Before launch

- Fill in the legal pages' placeholders: `privacy.html` names an unspecified "third-party email service provider" that delivers notification emails — replace that with the actual provider. `refunds.html` is a draft with several `[ASSUMPTION]`-tagged decisions (billing cadence, deposit handling on early cancellation, proration on upgrade/downgrade) that need a real business decision before publishing. These live in `src/`; re-run `python scripts/build.py` after editing them.
- Have the four legal pages (`terms.html`, `privacy.html`, `cookies.html`, `refunds.html`) reviewed by a lawyer before go-live, in both languages; they were drafted to match the site's actual data practices but intentionally invent no registration numbers, addresses or prices.
- Confirm the WhatsApp number and `info@azuum.cloud` address throughout the footer and legal pages are correct and monitored.
- Review the Arabic `<title>`/meta descriptions in `src/seo-ar.json` — they were written for natural Saudi search phrasing, not by a native-speaking marketer; a native review before launch is worthwhile.
- Run `python scripts/build.py` once more right before the final push, so cached assets on the live server are invalidated correctly.
