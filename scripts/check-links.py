#!/usr/bin/env python3
"""Check that every href/src/poster in docs/ resolves to a real file.

Understands the site's clean URLs: an extensionless internal path like
/about or /ar/about resolves to docs/about.html / docs/ar/about.html, and
/ or /ar/ resolves to the matching index.html. A path with a file
extension (css/js/images/the PDF download/etc.) resolves directly under
docs/. External links (a scheme, //, mailto:, tel:) and bare #fragments
are skipped.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

ATTR_RE = re.compile(r'(?:href|src|poster)="([^"]+)"')
EXTERNAL_RE = re.compile(r'^([a-zA-Z][a-zA-Z0-9+.-]*:|//)')


def resolve(path):
    """path is root-absolute (starts with '/') or relative to the page."""
    if path in ("/", "/ar/"):
        return DOCS / path.strip("/") / "index.html" if path != "/" else DOCS / "index.html"
    clean = path.lstrip("/")
    last_segment = clean.rsplit("/", 1)[-1]
    if "." in last_segment:
        return DOCS / clean
    return DOCS / (clean + ".html")


def main():
    total = 0
    missing = []
    for f in sorted(DOCS.rglob("*.html")):
        html = f.read_text(encoding="utf-8")
        for m in ATTR_RE.finditer(html):
            value = m.group(1)
            path, _, _frag = value.partition("#")
            path, _, _query = path.partition("?")
            if not path or EXTERNAL_RE.match(value):
                continue
            total += 1
            if not path.startswith("/"):
                # relative to the page's own directory (shouldn't normally happen,
                # since build.py root-absolutizes every internal reference)
                target = (f.parent / path).resolve()
            else:
                target = resolve(path).resolve()
            if not target.exists():
                missing.append((str(f.relative_to(ROOT)), value))

    print(f"checked {total} links, {len(missing)} missing")
    for file_, value in missing:
        print(f"  {file_}: {value}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
