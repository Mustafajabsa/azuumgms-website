#!/usr/bin/env python3
"""Build docs/ from the bilingual page sources in src/.

English pages are written to docs/<page>.html (lang="en", dir="ltr", i-ar
content removed). Arabic pages are written to docs/ar/<page>.html (lang="ar",
dir="rtl", i-en content removed, images/alt/placeholder/option text swapped
to their Arabic data-ar-src/data-ar/data-ph-ar values). 404.html is copied
once to docs/404.html, kept bilingual (both languages shown), since Caddy
serves it for a missing path under either language.

Only src/ (and scripts/) are edited by hand; docs/ is fully generated and
committed so the server only needs `git pull`. Re-run after any change to
src/, then review `git diff docs/`.
"""
import html as html_entities
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
DOCS = ROOT / "docs"
SITE = "https://azuum.cloud"

PAGES = [
    "index", "about", "modules", "workshop", "apps", "onboarding", "finance",
    "security", "packages", "zatca", "login", "faq", "contact", "terms", "privacy",
    "cookies", "refunds",
]

# Single switch for every ZATCA e-invoicing text on the site: see README's "ZATCA status
# switch" section. Flip "zatca_status" in site-config.json and rebuild; every {{ZATCA_*}}
# token below (used in src/index.html, src/faq.html and src/zatca.html) is substituted from
# here, so the wording changes everywhere in one edit instead of being hand-updated per page.
SITE_CONFIG = json.loads((SRC / "site-config.json").read_text(encoding="utf-8"))
ZATCA_STATUS = SITE_CONFIG["zatca_status"]

ZATCA_COPY = {
    "testing": {
        "en": {
            "status_line": "ZATCA e-invoicing (Phase 2) \u2013 in final testing, coming soon",
            "badge": "Coming soon",
            "cta": "Register your interest",
            "card_desc": "Phase 2 (Fatoora) integration, in final testing against ZATCA\u2019s sandbox.",
        },
        "ar": {
            "status_line": "\u0627\u0644\u0641\u0648\u062a\u0631\u0629 \u0627\u0644\u0625\u0644\u0643\u062a\u0631\u0648\u0646\u064a\u0629 - \u0627\u0644\u0645\u0631\u062d\u0644\u0629 \u0627\u0644\u062b\u0627\u0646\u064a\u0629: \u0641\u064a \u0645\u0631\u062d\u0644\u0629 \u0627\u0644\u0627\u062e\u062a\u0628\u0627\u0631 \u0627\u0644\u0646\u0647\u0627\u0626\u064a\u060c \u0642\u0631\u064a\u0628\u064b\u0627",
            "badge": "\u0642\u0631\u064a\u0628\u064b\u0627",
            "cta": "\u0633\u062c\u0651\u0644 \u0627\u0647\u062a\u0645\u0627\u0645\u0643",
            "card_desc": "\u062a\u0643\u0627\u0645\u0644 \u0627\u0644\u0645\u0631\u062d\u0644\u0629 \u0627\u0644\u062b\u0627\u0646\u064a\u0629 (\u0641\u0627\u062a\u0648\u0631\u0629)\u060c \u0641\u064a \u0627\u0644\u0627\u062e\u062a\u0628\u0627\u0631 \u0627\u0644\u0646\u0647\u0627\u0626\u064a \u0645\u0639 \u0628\u064a\u0626\u0629 \u0627\u062e\u062a\u0628\u0627\u0631 \u0647\u064a\u0626\u0629 \u0627\u0644\u0632\u0643\u0627\u0629 \u0648\u0627\u0644\u0636\u0631\u064a\u0628\u0629 \u0648\u0627\u0644\u062c\u0645\u0627\u0631\u0643.",
        },
    },
    "available": {
        "en": {
            "status_line": "ZATCA e-invoicing (Phase 2) integration",
            "badge": "Included",
            "cta": "Book a demo",
            "card_desc": "Every invoice checked, signed, chained and sent to ZATCA automatically.",
        },
        "ar": {
            "status_line": "\u062a\u0643\u0627\u0645\u0644 \u0627\u0644\u0641\u0648\u062a\u0631\u0629 \u0627\u0644\u0625\u0644\u0643\u062a\u0631\u0648\u0646\u064a\u0629 - \u0627\u0644\u0645\u0631\u062d\u0644\u0629 \u0627\u0644\u062b\u0627\u0646\u064a\u0629",
            "badge": "\u0645\u062a\u0627\u062d",
            "cta": "\u0627\u062d\u062c\u0632 \u0639\u0631\u0636\u064b\u0627 \u062a\u0648\u0636\u064a\u062d\u064a\u064b\u0627",
            "card_desc": "\u0643\u0644 \u0641\u0627\u062a\u0648\u0631\u0629 \u062a\u064f\u0641\u062d\u0635 \u0648\u062a\u064f\u0648\u0642\u0651\u0639 \u0648\u062a\u064f\u0633\u0644\u0633\u0644 \u0648\u062a\u064f\u0631\u0633\u0644 \u0625\u0644\u0649 \u0641\u0627\u062a\u0648\u0631\u0629 \u062a\u0644\u0642\u0627\u0626\u064a\u0627\u064b.",
        },
    },
}

ZATCA_TOKEN_RE = re.compile(r"\{\{ZATCA_([A-Z_]+)\}\}")


def apply_zatca_tokens(html, lang):
    data = ZATCA_COPY[ZATCA_STATUS][lang]
    return ZATCA_TOKEN_RE.sub(lambda m: data[m.group(1).lower()], html)

# Reused as-is in the homepage's and the About page's JSON-LD (they describe the same
# organization). Keep this the single place that defines it.
ORGANIZATION = {
    "@type": "Organization", "name": "AzuumGMS", "url": SITE + "/",
    "logo": SITE + "/favicon-192.png", "email": "info@azuum.cloud",
    "sameAs": ["https://www.instagram.com/azuumgms"],
}

VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}

TOKEN_RE = re.compile(r'<(?:[^<>"\']|"[^"]*"|\'[^\']*\')*>', re.S)
TAGNAME_RE = re.compile(r'^<\s*(/?)\s*([a-zA-Z][a-zA-Z0-9]*)')
ATTR_RE = re.compile(
    r'([a-zA-Z_:][-a-zA-Z0-9_:.]*)\s*(?:=\s*("[^"]*"|\'[^\']*\'|[^\s"\'=<>`/]+))?'
)


def load_seo_ar():
    return json.loads((SRC / "seo-ar.json").read_text(encoding="utf-8"))


SEO_AR = load_seo_ar()


# ---------------------------------------------------------------- tokenizer
def tokenize(html):
    tokens, pos = [], 0
    for m in TOKEN_RE.finditer(html):
        if m.start() > pos:
            tokens.append(("text", html[pos:m.start()]))
        tokens.append(("tag", m.group(0)))
        pos = m.end()
    if pos < len(html):
        tokens.append(("text", html[pos:]))
    return tokens


def parse_tag(raw):
    m = TAGNAME_RE.match(raw)
    if m is None:
        return None, {}, [], False, True
    is_end = bool(m.group(1))
    name = m.group(2).lower()
    inner = raw[m.end():-1]  # strip leading "<[/]name" and trailing ">"
    self_closed = inner.rstrip().endswith("/")
    if self_closed:
        inner = inner.rstrip()[:-1]
    attrs = {}
    order = []
    for am in ATTR_RE.finditer(inner):
        key = am.group(1)  # keep original case: SVG attrs like viewBox are case-sensitive
        val = am.group(2)
        if val is None:
            val = ""
        elif val and val[0] in "\"'":
            val = val[1:-1]
        attrs[key] = val
        order.append(key)
    void = name in VOID_TAGS or self_closed
    return name, attrs, order, is_end, void


def build_tag(name, attrs, order, is_end, void):
    if is_end:
        return "</" + name + ">"
    parts = ["<" + name]
    for k in order:
        if k not in attrs:
            continue
        v = attrs[k]
        if v == "" and k in ("required", "checked", "hidden", "novalidate", "disabled", "readonly"):
            parts.append(" " + k)
        else:
            parts.append(' %s="%s"' % (k, v))
    parts.append("/>" if void else ">")
    return "".join(parts)


# -------------------------------------------------------------- URL rewrite
INTERNAL_PAGES = set(PAGES) | {"404"}
EXTERNAL_RE = re.compile(r'^([a-zA-Z][a-zA-Z0-9+.-]*:|#|//)')


def page_root(lang):
    return "/ar/" if lang == "ar" else "/"


def rewrite_url(value, lang):
    if not value or EXTERNAL_RE.match(value):
        return value
    path, _, frag = value.partition("#")
    path, _, _query = path.partition("?")
    if path.endswith(".html"):
        name = path[:-5]
        if name not in INTERNAL_PAGES:
            # unknown .html reference; still make it root-absolute
            return "/" + path + (("#" + frag) if frag else "")
        if name == "index":
            out = page_root(lang)
        else:
            out = page_root(lang) + name + ".html"
        return out + (("#" + frag) if frag else "")
    # static asset: root-absolute, shared by both languages, no query (added
    # back later by version-assets.py)
    return "/" + path.lstrip("/") + (("#" + frag) if frag else "")


URL_ATTRS = ("href", "src", "poster")


# ---------------------------------------------------------- page transform
def transform(html, lang, page):
    """lang: 'en', 'ar', or 'bilingual' (404 only)."""
    tokens = tokenize(html)
    out = []
    skip_tag = None
    skip_depth = 0
    text_override = {"active": False, "tag": None, "depth": 0}
    rename_stack = {}  # orig tagname -> stack of replacement names for its end tag

    for kind, content in tokens:
        if kind == "text":
            if skip_tag is None and not text_override["active"]:
                out.append(content)
            elif text_override["active"]:
                pass  # swallow original text; override text was already emitted
            continue

        name, attrs, order, is_end, void = parse_tag(content)
        if name is None:
            if skip_tag is None and not text_override["active"]:
                out.append(content)
            continue

        if skip_tag is not None:
            if name == skip_tag:
                if is_end:
                    skip_depth -= 1
                    if skip_depth == 0:
                        skip_tag = None
                elif not void:
                    skip_depth += 1
            continue

        if text_override["active"] and is_end and name == text_override["tag"]:
            text_override["active"] = False
            out.append(build_tag(name, attrs, order, is_end, void))
            continue

        if is_end:
            stack = rename_stack.get(name)
            if stack:
                out.append("</" + stack.pop() + ">")
            else:
                out.append(content)
            continue

        classes = attrs.get("class", "").split()
        drop_class = {"en": "i-ar", "ar": "i-en"}.get(lang)
        if drop_class and drop_class in classes:
            if void:
                continue
            skip_tag = name
            skip_depth = 1
            continue
        if lang == "bilingual" and "data-lang-toggle" in attrs:
            if void:
                continue
            skip_tag = name
            skip_depth = 1
            continue

        # language toggle: button -> real link to the counterpart page
        if "data-lang-toggle" in attrs and lang in ("en", "ar"):
            orig_name = name
            other = "ar" if lang == "en" else "en"
            attrs.pop("data-lang-toggle", None)
            attrs["href"] = page_root(other) + ("" if page == "index" else page + ".html")
            attrs["data-lang-link"] = other
            order = ["href"] + [o for o in order if o != "data-lang-toggle"] + ["data-lang-link"]
            out.append(build_tag("a", attrs, order, is_end, void))
            if not void:
                rename_stack.setdefault(orig_name, []).append("a")
            continue

        # per-language attribute resolution
        ar = (lang == "ar")
        if "data-ar-src" in attrs:
            if ar:
                attrs["src"] = attrs["data-ar-src"]
            attrs.pop("data-ar-src", None)
            order = [o for o in order if o != "data-ar-src"]
        if "data-ar" in attrs and name != "option":
            if ar:
                if "alt" in attrs:
                    attrs["alt"] = attrs["data-ar"]
                elif "aria-label" in attrs:
                    attrs["aria-label"] = attrs["data-ar"]
                if "title" in attrs:
                    attrs["title"] = attrs["data-ar"]
            attrs.pop("data-ar", None)
            order = [o for o in order if o != "data-ar"]
        if "data-ph-ar" in attrs:
            if ar:
                attrs["placeholder"] = attrs["data-ph-ar"]
            attrs.pop("data-ph-ar", None)
            order = [o for o in order if o != "data-ph-ar"]

        if name == "option" and "data-ar" in attrs:
            override = attrs.pop("data-ar")
            order = [o for o in order if o != "data-ar"]
            if ar and not void:
                text_override.update(active=True, tag=name, depth=1)

        for ua in URL_ATTRS:
            if ua in attrs:
                attrs[ua] = rewrite_url(attrs[ua], lang if lang != "bilingual" else "en")

        out.append(build_tag(name, attrs, order, is_end, void))
        if name == "option" and "data-ar" not in attrs and text_override["active"] and text_override["tag"] == name:
            out.append(override)

    return "".join(out)


# -------------------------------------------------------------------- <head>
TITLE_RE = re.compile(r"<title>.*?</title>", re.S)
DESC_RE = re.compile(r'(<meta name="description" content=")[^"]*(")')
CANON_RE = re.compile(r'<link rel="canonical" href="[^"]*">')
OGTITLE_RE = re.compile(r'(<meta property="og:title" content=")[^"]*(")')
OGDESC_RE = re.compile(r'(<meta property="og:description" content=")[^"]*(")')
OGURL_RE = re.compile(r'(<meta property="og:url" content=")[^"]*(")')
OGIMGH_RE = re.compile(r'<meta property="og:image:height" content="630">')
TWTITLE_RE = re.compile(r'(<meta name="twitter:title" content=")[^"]*(")')
TWDESC_RE = re.compile(r'(<meta name="twitter:description" content=")[^"]*(")')
HTML_TAG_RE = re.compile(r'<html lang="en">')
JSONLD_RE = re.compile(r'<script type="application/ld\+json">.*?</script>', re.S)


def canonical_url(page, lang):
    if page == "index":
        return SITE + page_root(lang)
    return SITE + page_root(lang) + page + ".html"


def head_rewrite(html, page, lang):
    en_title_m = TITLE_RE.search(html)
    en_title = re.sub(r"</?title>", "", en_title_m.group(0))
    en_desc_m = DESC_RE.search(html)
    en_desc = en_desc_m.group(0)
    en_desc = re.sub(r'^<meta name="description" content="', "", en_desc)
    en_desc = re.sub(r'"$', "", en_desc)

    if lang == "ar":
        title, desc = SEO_AR[page]["title"], SEO_AR[page]["description"]
    else:
        title, desc = en_title, en_desc

    html = TITLE_RE.sub("<title>" + title + "</title>", html, count=1)
    html = DESC_RE.sub(r'\g<1>' + desc.replace("\\", "\\\\") + r'\g<2>', html, count=1)

    canon = canonical_url(page, lang)
    hreflang = (
        '<link rel="canonical" href="%s">'
        '<link rel="alternate" hreflang="en" href="%s">'
        '<link rel="alternate" hreflang="ar" href="%s">'
        '<link rel="alternate" hreflang="x-default" href="%s">'
    ) % (canon, canonical_url(page, "en"), canonical_url(page, "ar"), canonical_url(page, "en"))
    html = CANON_RE.sub(hreflang, html, count=1)

    html = OGTITLE_RE.sub(r'\g<1>' + title.replace("\\", "\\\\") + r'\g<2>', html, count=1)
    html = OGDESC_RE.sub(r'\g<1>' + desc.replace("\\", "\\\\") + r'\g<2>', html, count=1)
    html = OGURL_RE.sub(r'\g<1>' + canon + r'\g<2>', html, count=1)
    locale, alt_locale = ("ar_SA", "en_US") if lang == "ar" else ("en_US", "ar_SA")
    locale_block = (
        '<meta property="og:image:height" content="630">'
        '<meta property="og:locale" content="%s">'
        '<meta property="og:locale:alternate" content="%s">'
    ) % (locale, alt_locale)
    html = OGIMGH_RE.sub(locale_block, html, count=1)
    html = TWTITLE_RE.sub(r'\g<1>' + title.replace("\\", "\\\\") + r'\g<2>', html, count=1)
    html = TWDESC_RE.sub(r'\g<1>' + desc.replace("\\", "\\\\") + r'\g<2>', html, count=1)

    if lang == "ar":
        html = HTML_TAG_RE.sub('<html lang="ar" dir="rtl">', html, count=1)
    else:
        html = HTML_TAG_RE.sub('<html lang="en" dir="ltr">', html, count=1)

    if page == "index":
        html = JSONLD_RE.sub(lambda m: json_ld(lang), html, count=1)
    elif page == "about":
        html = JSONLD_RE.sub(lambda m: about_json_ld(lang, title, desc, canon), html, count=1)

    return html


def json_ld(lang):
    ar = lang == "ar"
    desc = SEO_AR["index"]["description"] if ar else (
        "Garage management software connecting job cards, appointments, parts, "
        "purchasing and reports in one bilingual platform."
    )
    data = {
        "@context": "https://schema.org",
        "@graph": [
            dict(ORGANIZATION),
            {
                "@type": "SoftwareApplication", "name": "Azuum GMS",
                "applicationCategory": "BusinessApplication",
                "operatingSystem": "Web, Android, iOS",
                "description": desc,
                "url": SITE + page_root(lang),
                "inLanguage": lang,
            },
        ],
    }
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "</script>"


def about_json_ld(lang, title, desc, canon):
    data = {
        "@context": "https://schema.org",
        "@graph": [
            dict(ORGANIZATION),
            {
                "@type": "AboutPage", "name": title, "description": desc,
                "url": canon, "inLanguage": lang,
                "mainEntity": {"@type": "Organization", "name": "AzuumGMS"},
            },
        ],
    }
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "</script>"


# ------------------------------------------------------------------ FAQPage
# The FAQ page's JSON-LD is extracted from its own rendered <details class="faq">
# items rather than hand-duplicated, so it is always exactly the visible text -
# the two can never drift apart because there is only one copy of the words.
FAQ_ITEM_RE = re.compile(r'<details class="faq"><summary>(.*?)</summary>(.*?)</details>', re.S)
TAG_STRIP_RE = re.compile(r'<[^>]+>')


def plain_text(fragment):
    return html_entities.unescape(TAG_STRIP_RE.sub('', fragment)).strip()


def inject_faq_jsonld(rendered_html, lang):
    items = [
        {
            "@type": "Question",
            "name": plain_text(q),
            "acceptedAnswer": {"@type": "Answer", "text": plain_text(a)},
        }
        for q, a in FAQ_ITEM_RE.findall(rendered_html)
    ]
    data = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": items}
    script = '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "</script>"
    return JSONLD_RE.sub(lambda m: script, rendered_html, count=1)


# ------------------------------------------------------------------- README
def build_page(page):
    html = (SRC / (page + ".html")).read_text(encoding="utf-8")
    en = head_rewrite(html, page, "en")
    en = transform(en, "en", page)
    en = apply_zatca_tokens(en, "en")
    if page in ("faq", "zatca"):
        en = inject_faq_jsonld(en, "en")
    (DOCS / (page + ".html")).write_text(en, encoding="utf-8")

    ar = head_rewrite(html, page, "ar")
    ar = transform(ar, "ar", page)
    ar = apply_zatca_tokens(ar, "ar")
    if page in ("faq", "zatca"):
        ar = inject_faq_jsonld(ar, "ar")
    (DOCS / "ar" / (page + ".html")).write_text(ar, encoding="utf-8")


def build_404():
    html = (SRC / "404.html").read_text(encoding="utf-8")
    html = html.replace('<html lang="en">', '<html lang="en" class="bilingual-404">', 1)
    html = transform(html, "bilingual", "404")
    (DOCS / "404.html").write_text(html, encoding="utf-8")


def write_sitemap():
    today = "2026-12-25"
    entries = []
    for page in PAGES:
        for lang in ("en", "ar"):
            loc = canonical_url(page, lang)
            entries.append(
                "<url><loc>%s</loc>"
                '<xhtml:link rel="alternate" hreflang="en" href="%s"/>'
                '<xhtml:link rel="alternate" hreflang="ar" href="%s"/>'
                '<xhtml:link rel="alternate" hreflang="x-default" href="%s"/>'
                "<lastmod>%s</lastmod></url>"
                % (loc, canonical_url(page, "en"), canonical_url(page, "ar"), canonical_url(page, "en"), today)
            )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(entries) + "\n</urlset>\n"
    )
    (DOCS / "sitemap.xml").write_text(xml, encoding="utf-8")


def main():
    (DOCS / "ar").mkdir(parents=True, exist_ok=True)
    for page in PAGES:
        build_page(page)
    build_404()
    shutil.copyfile(SRC / "site.css", DOCS / "site.css")
    shutil.copyfile(SRC / "site.js", DOCS / "site.js")
    shutil.copyfile(SRC / "boot.js", DOCS / "boot.js")
    downloads_src = SRC / "downloads"
    if downloads_src.is_dir():
        downloads_out = DOCS / "downloads"
        downloads_out.mkdir(parents=True, exist_ok=True)
        for f in downloads_src.iterdir():
            if f.is_file():
                shutil.copyfile(f, downloads_out / f.name)
    write_sitemap()
    subprocess.run([sys.executable, str(ROOT / "scripts" / "version-assets.py")], check=True)
    print("build complete")


if __name__ == "__main__":
    main()
