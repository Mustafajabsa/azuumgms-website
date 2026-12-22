# Azuum GMS website

Bilingual (English / Arabic) marketing website for Azuum GMS, the garage management system.

## Pages

| File (in `docs/`) | Page |
|---|---|
| `index.html` | Home |
| `modules.html` | Modules |
| `workshop.html` | Workshop and job cards |
| `apps.html` | Staff app, customer app and white labeling |
| `onboarding.html` | Onboarding steps |
| `finance.html` | Finance and reports |
| `security.html` | Roles and security |
| `packages.html` | Packages |
| `contact.html` | Contact / book a demo |
| `terms.html` | Terms of service |
| `privacy.html` | Privacy policy |
| `cookies.html` | Cookies policy |
| `refunds.html` | Refunds and cancellation (draft) |
| `404.html` | Not-found page |

## Structure

- `site.css`: all styles (light and dark themes, right-to-left layout), plus the self-hosted `@font-face` rules
- `site.js`: language switch, theme, animations, interactive demos and the contact form submit handler
- `boot.js`: the only inline-script-free bootstrap, loaded before paint to set theme/language/direction ahead of render (required by the site's Content-Security-Policy, which allows no inline scripts)
- `img/`: app screenshots (WebP)
- `video/`: product video and poster
- `fonts/`: self-hosted woff2 files for every font/weight/subset the site actually uses (no requests to fonts.googleapis.com or fonts.gstatic.com)
- `sitemap.xml`, `robots.txt`: SEO plumbing
- `og-image.png`: the Open Graph / Twitter card image (1200x630), built from an existing app screenshot

The site is a static site with no build step: everything in `docs/` is served as-is.

## Hosting

The live site is served from `docs/` by Caddy on the same Droplet that hosts the AzuumGMS API, at `https://azuum.cloud` (the `www` subdomain redirects to the apex domain). Caddy serves clean URLs and `.html` links interchangeably, falls back to `/404.html` for missing pages, and attaches a Content-Security-Policy header to every response:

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

Then open `http://localhost:8000`. The contact form will fail locally (`https://api.azuum.cloud` only resolves against the live server and the browser will show a CORS/connection error) — that's expected; check the Network tab to confirm the request shape instead.

## Asset versioning

Every CSS/JS/font/image/video URL carries a `?v=<content hash>` query string so that assets can be cached for a year (`immutable`) while still busting the cache the moment a file's bytes change. After editing any such asset, regenerate the hashes:

```
python scripts/version-assets.py
```

It hashes every asset under `docs/` and rewrites the `?v=...` on every reference to it across the `.html` pages and `site.css`. Stdlib only, safe to re-run (it's idempotent if nothing changed).

## Before launch

- Fill in the legal pages' placeholders: `privacy.html` names an unspecified "third-party email service provider" that delivers notification emails — replace that with the actual provider. `refunds.html` is a draft with several `[ASSUMPTION]`-tagged decisions (billing cadence, deposit handling on early cancellation, proration on upgrade/downgrade) that need a real business decision before publishing.
- Have the four legal pages (`terms.html`, `privacy.html`, `cookies.html`, `refunds.html`) reviewed by a lawyer before go-live; they were drafted to match the site's actual data practices but intentionally invent no registration numbers, addresses or prices.
- Confirm the WhatsApp number and `info@azuum.cloud` address throughout the footer and legal pages are correct and monitored.
- Run `python scripts/version-assets.py` once more right before the final push, so cached assets on the live server are invalidated correctly.
