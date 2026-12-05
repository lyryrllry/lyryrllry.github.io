#!/usr/bin/env python3
"""Build WebP display copies; never modify the original photographs.

Usage: python scripts/optimize_images.py
Install dependencies first: python -m pip install -r scripts/requirements-images.txt

Active gallery links in index.html are the source of truth. Links may keep the
original in href or in data-original when href points at a display copy.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from html.parser import HTMLParser
import io
import json
import os
from pathlib import Path
import sys
import tempfile
from urllib.parse import unquote, urlsplit

try:
    import PIL
    from PIL import Image, ImageCms, ImageOps, features
except ImportError:
    sys.exit("Pillow is required: python -m pip install -r scripts/requirements-images.txt")


ROOT = Path(__file__).resolve().parent.parent
OUTPUT = Path("img/optimized")
MANIFEST = OUTPUT / "manifest.json"
SETTINGS = {
    "pipeline_version": 1,
    "format": "webp",
    "quality": 82,
    "method": 6,
    "resampling": "lanczos",
    "color": "convert embedded profiles to sRGB; otherwise assume sRGB",
    "metadata": "strip EXIF; retain converted sRGB color profile where needed",
    "pillow_version": PIL.__version__,
    "webp_version": features.version("webp"),
    "gallery_widths": [480, 960, 1600],
    "hero_widths": [960, 1920],
    "about_widths": [480, 960],
}


class GallerySources(HTMLParser):
    """HTMLParser skips commented markup, including disabled photographs."""

    def __init__(self) -> None:
        super().__init__()
        self.sources: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        attributes = dict(attrs)
        source = attributes.get("data-original") or attributes.get("href") or ""
        url = urlsplit(source)
        if url.scheme or url.netloc:
            return
        path = Path(unquote(url.path).removeprefix("./"))
        if path.parent == Path("img/pp") and path.suffix.lower() in (".jpg", ".jpeg", ".png"):
            source = path.as_posix()
            if source not in self.sources:
                self.sources.append(source)


def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def atomic_write(path: Path, content: bytes) -> None:
    """Avoid partial files, and leave identical files (including mtime) alone."""
    if path.exists() and path.read_bytes() == content:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def display_rgb(image: Image.Image, source: str) -> tuple[Image.Image, bytes | None]:
    profile = image.info.get("icc_profile")
    if profile:
        try:
            srgb = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))
            converted = ImageCms.profileToProfile(
                image,
                ImageCms.ImageCmsProfile(io.BytesIO(profile)),
                srgb,
                outputMode="RGB",
            )
            return converted, srgb.tobytes()
        except (ImageCms.PyCMSError, OSError, ValueError) as error:
            raise ValueError(f"Cannot safely convert the color profile of {source}: {error}") from error
    return image.convert("RGB"), None


def variants_exist(entry: dict, widths: list[int]) -> bool:
    variants = entry.get("variants", {})
    if set(variants) != {str(width) for width in widths}:
        return False
    for variant in variants.values():
        path = ROOT / variant["path"]
        if not path.is_file() or path.stat().st_size != variant.get("bytes"):
            return False
        if digest(path) != variant.get("sha256"):
            return False
    return True


def generate(job: tuple[str, list[int], dict | None]) -> tuple[str, dict, bool]:
    source, widths, previous = job
    source_path = ROOT / source
    source_hash = digest(source_path)
    if previous and previous.get("source_sha256") == source_hash and variants_exist(previous, widths):
        return source, previous, False

    with Image.open(source_path) as original:
        oriented = ImageOps.exif_transpose(original)
        image, profile = display_rgb(oriented, source)
    entry = {
        "source": source,
        "source_sha256": source_hash,
        "original_bytes": source_path.stat().st_size,
        "width": image.width,
        "height": image.height,
        "variants": {},
    }
    source_relative = Path(source).relative_to("img")
    for nominal_width in widths:
        width = min(nominal_width, image.width)
        height = max(1, round(image.height * width / image.width))
        resized = image.resize((width, height), Image.Resampling.LANCZOS)
        output = OUTPUT / source_relative.parent / f"{source_relative.stem}-{nominal_width}.webp"
        buffer = io.BytesIO()
        options = {"quality": SETTINGS["quality"], "method": SETTINGS["method"]}
        if profile:
            options["icc_profile"] = profile
        resized.save(buffer, format="WEBP", **options)
        content = buffer.getvalue()
        atomic_write(ROOT / output, content)
        entry["variants"][str(nominal_width)] = {
            "path": output.as_posix(),
            "width": width,
            "height": height,
            "bytes": len(content),
            "sha256": hashlib.sha256(content).hexdigest(),
        }
    image.close()
    return source, entry, True


def mib(size: int) -> str:
    return f"{size / 1024 / 1024:.2f} MiB"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="Regenerate even when source and settings match")
    parser.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1), help="Concurrent images (default: up to 4)")
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be at least 1")
    if not features.check("webp"):
        parser.error("This Pillow installation lacks WebP support; reinstall Pillow from a wheel")

    gallery = GallerySources()
    gallery.feed((ROOT / "index.html").read_text(encoding="utf-8"))
    if not gallery.sources:
        parser.error("No active original gallery links found in index.html (href or data-original)")
    sources = [(source, SETTINGS["gallery_widths"]) for source in gallery.sources]
    sources += [(f"img/slider{number}.jpg", SETTINGS["hero_widths"]) for number in range(1, 6)]
    sources += [("img/about-img.jpg", SETTINGS["about_widths"])]
    missing = [source for source, _ in sources if not (ROOT / source).is_file()]
    if missing:
        parser.error("Missing original image(s): " + ", ".join(missing))

    previous = {}
    if (ROOT / MANIFEST).is_file() and not args.force:
        saved = json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))
        if saved.get("version") == 1 and saved.get("settings") == SETTINGS:
            previous = saved.get("images", {})

    jobs = [(source, widths, previous.get(source)) for source, widths in sources]
    entries = {}
    regenerated = 0
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        for source, entry, changed in executor.map(generate, jobs):
            entries[source] = entry
            regenerated += changed

    manifest = {"version": 1, "settings": SETTINGS, "images": entries}
    atomic_write(ROOT / MANIFEST, (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))

    print(f"Processed {len(entries)} originals: {regenerated} regenerated, {len(entries) - regenerated} unchanged.")
    print(f"Originals preserved: {mib(sum(entry['original_bytes'] for entry in entries.values()))}")
    gallery_originals = sum(entries[source]["original_bytes"] for source in gallery.sources)
    print(f"Gallery originals ({len(gallery.sources)} photos): {mib(gallery_originals)}")
    for width in SETTINGS["gallery_widths"]:
        total = sum(entries[source]["variants"][str(width)]["bytes"] for source in gallery.sources)
        print(f"Gallery {width}px copies: {mib(total)} ({100 * (1 - total / gallery_originals):.1f}% smaller)")
    print(f"All generated variants: {mib(sum(v['bytes'] for entry in entries.values() for v in entry['variants'].values()))}")
    print(f"Manifest: {MANIFEST}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"Image generation failed: {error}")
