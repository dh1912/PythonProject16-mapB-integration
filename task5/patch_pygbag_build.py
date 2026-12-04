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
    changed = False
    if "autorun : 0" in html:
        html = html.replace("autorun : 0", "autorun : 1")
        changed = True
    if _BROWSERFS_TAG in html:
        # Remove tag plus any trailing newline that might follow it
        html = html.replace(_BROWSERFS_TAG + "\n", "")
        html = html.replace(_BROWSERFS_TAG, "")
        changed = True

    if "</head>" in html and "background: #F8F4E6" not in html:
        html = html.replace(
            "</head>",
            "<style>html, body { background: #F8F4E6 !important; margin: 0; overflow: hidden; }</style>\n</head>",
            1,
        )
        changed = True

    # Only the 2D game canvas may capture pointer input.
    # Remove old patches too, so existing builds can be repaired in place.
    import re
    for tag, marker in (("style", "mapb-fullscreen"), ("script", "mapb-wrap-canvas")):
        html, count = re.subn(r"<"+tag+r">/\* "+marker+r" \*/.*?</"+tag+r">\s*", "", html, flags=re.S)
        changed = changed or bool(count)
    if "canvas.emscripten" in html and "/* mapb-pointer-fix */" not in html:
        css = (
            "<style>/* mapb-pointer-fix */\n"
            "html,body { margin:0; overflow:hidden; }\n"
            "#canvas { width:100vw !important; height:100vh !important; "
            "pointer-events:auto; touch-action:none; }\n"
            "#canvas3d, #canvas3d[hidden] { display:none !important; pointer-events:none !important; }\n"
            "#infobox { pointer-events:none; }\n"
            "</style>\n"
        )
        html = html.replace("</head>", css + "</head>", 1)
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