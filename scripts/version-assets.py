#!/usr/bin/env python3
"""Recompute ?v=<hash> cache-busting query strings for the site's static assets.

For every css/js/font/image/video file under docs/, this computes a short
content hash and rewrites every reference to that file (in docs/*.html,
docs/ar/*.html, and site.css) to carry "?v=<hash>". References may be
root-absolute ("/img/x.webp", used by the HTML pages) or plain relative
("fonts/x.woff2", used by site.css); either form is matched and rewritten
in place, keeping whichever form was already there. This is normally run
as the last step of scripts/build.py, not by hand. Stdlib only.

Usage:
    python scripts/version-assets.py
"""
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

ASSET_EXTS = {
    ".css", ".js",
    ".woff2",
    ".webp", ".png", ".jpg", ".jpeg", ".svg", ".ico",
    ".mp4",
}

HASH_LEN = 8


def content_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:HASH_LEN]


def iter_assets():
    for path in sorted(DOCS.rglob("*")):
        if path.is_file() and path.suffix.lower() in ASSET_EXTS:
            yield path


def main() -> None:
    assets = {}
    for path in iter_assets():
        rel = path.relative_to(DOCS).as_posix()
        assets[rel] = content_hash(path)

    targets = (
        sorted(DOCS.glob("*.html"))
        + sorted((DOCS / "ar").glob("*.html"))
        + [DOCS / "site.css"]
    )

    changed_files = 0
    changed_refs = 0
    for target in targets:
        if not target.exists():
            continue
        text = target.read_text(encoding="utf-8")
        original = text
        for rel, digest in assets.items():
            pattern = re.compile(
                r"([(\"'])(/?)" + re.escape(rel) + r"(?:\?v=[0-9a-fA-F]+)?(?=[\"')])"
            )
            text, n = pattern.subn(r"\g<1>\g<2>" + rel + "?v=" + digest, text)
            changed_refs += n
        if text != original:
            target.write_text(text, encoding="utf-8")
            changed_files += 1
            print(f"updated {target.relative_to(ROOT)}")

    print(f"{len(assets)} assets hashed, {changed_refs} references rewritten in {changed_files} files")


if __name__ == "__main__":
    main()
