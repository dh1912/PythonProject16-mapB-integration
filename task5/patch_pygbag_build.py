"""Remove dead-code BrowserFS tag that Pygbag 0.9.3 template points to 404 URL.

Run after pygbag build. Does not load or mock BrowserFS; Pygbag maintainer confirms
this script is no longer used. Edits only HTML build, not game source.
"""
from __future__ import annotations

import argparse
from pathlib import Path

# Exact tag Pygbag 0.9.3 template injects into index.html header.
# It loads browserfs.min.js from CDN which returns 404 and is never used.
# Tag may appear with or without a trailing newline in different templates.
_BROWSERFS_TAG = '<script src="https://pygame-web.github.io/cdn/0.9.3//browserfs.min.js"></script>'


def patch_build(build_dir: Path) -> bool:
    """Remove exact BrowserFS 0.9.3 tag if template still generates it."""
    index = build_dir / "index.html"
    if not index.is_file():
        raise FileNotFoundError(f"Build file not found: {index}")
    html = index.read_text(encoding="utf-8")

    # Pygbag 0.9.3 template uses autorun: 0, which waits for user media
    # engagement that never fires in headless Chromium. Force auto-run so
    # the game starts after WASM loads without requiring a click.
    if "autorun : 0" in html:
        html = html.replace("autorun : 0", "autorun : 1")

    changed = False
    if _BROWSERFS_TAG in html:
        # Remove tag plus any trailing newline that might follow it
        html = html.replace(_BROWSERFS_TAG + "\n", "")
        html = html.replace(_BROWSERFS_TAG, "")
        changed = True

    if changed:
        index.write_text(html, encoding="utf-8", newline="")
    return changed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build_dir", type=Path, help="Pygbag build/web directory")
    args = parser.parse_args()
    changed = patch_build(args.build_dir)
    print("Removed BrowserFS dead-code tag." if changed else "No BrowserFS tag; build already clean.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())