#!/usr/bin/env python3
"""Apply generated photo variants to index.html without rewriting its comments."""

import json
from html import escape
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GALLERY_SIZES = (
    "(max-width: 500px) calc(100vw - 30px), "
    "(max-width: 575px) calc((100vw - 78px) / 4), "
    "(max-width: 767px) 116px, (max-width: 991px) 161px, "
    "(max-width: 1199px) 221px, 266px"
)
ABOUT_SIZES = (
    "(max-width: 575px) calc(100vw - 30px), "
    "(max-width: 767px) 510px, (max-width: 991px) 690px, "
    "(max-width: 1199px) 450px, 540px"
)


class PhotoMarkup(HTMLParser):
    def __init__(self, html, images):
        super().__init__(convert_charrefs=False)
        self.images = images
        self.edits = []
        self.line_offsets = [0]
        for line in html.splitlines(keepends=True):
            self.line_offsets.append(self.line_offsets[-1] + len(line))

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "a":
            photo = self.images.get(values.get("href"))
            if not photo or "1600" not in photo["variants"]:
                return
            values["data-preview"] = photo["variants"]["1600"]["path"]
        elif tag == "img":
            original = values.get("data-original", values.get("src"))
            photo = self.images.get(original)
            if not photo:
                return
            variants = photo["variants"]
            hero = "carousel-photo" in values.get("class", "").split()
            widths = ("960", "1920") if hero else ("480", "960")
            # Small originals can produce two equal-width variants. A srcset
            # must not contain duplicate width descriptors.
            candidates = {}
            for width in widths:
                variant = variants[width]
                candidates.setdefault(variant["width"], variant["path"])
            # A cover image may be wider than the viewport when cropped on a
            # portrait screen. Account for that to keep the hero sharp.
            hero_sizes = (
                f"(max-aspect-ratio: {photo['width']}/{photo['height']}) "
                f"{100 * photo['width'] / photo['height']:.4f}vh, 100vw"
            )
            values.update({
                "data-original": original,
                "src": variants[widths[0]]["path"],
                "srcset": ", ".join(f"{path} {width}w" for width, path in candidates.items()),
                "sizes": hero_sizes if hero else (
                    GALLERY_SIZES if "1600" in variants else ABOUT_SIZES
                ),
                "width": str(photo["width"]),
                "height": str(photo["height"]),
                "loading": "eager" if hero and values.get("fetchpriority") == "high" else "lazy",
                "decoding": "async",
            })
        else:
            return

        raw = self.get_starttag_text()
        updated = "<" + tag + "".join(
            " " + key if value is None else f' {key}="{escape(value, quote=True)}"'
            for key, value in values.items()
        ) + ">"
        line, column = self.getpos()
        start = self.line_offsets[line - 1] + column
        if raw != updated:
            self.edits.append((start, start + len(raw), updated))


def main():
    manifest_path = ROOT / "img/optimized/manifest.json"
    if not manifest_path.exists():
        raise SystemExit("Run python scripts/optimize_images.py first.")
    images = json.loads(manifest_path.read_text(encoding="utf-8"))["images"]
    for photo in images.values():
        for variant in photo["variants"].values():
            if not (ROOT / variant["path"]).is_file():
                raise SystemExit(f"Missing {variant['path']}; run optimize_images.py first.")
    page = ROOT / "index.html"
    html = page.read_text(encoding="utf-8")
    parser = PhotoMarkup(html, images)
    parser.feed(html)
    parser.close()
    for start, end, replacement in reversed(parser.edits):
        html = html[:start] + replacement + html[end:]
    if parser.edits:
        page.write_text(html, encoding="utf-8")
    print(f"Updated {len(parser.edits)} photo tags in index.html.")


if __name__ == "__main__":
    main()
