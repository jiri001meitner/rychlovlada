#!/usr/bin/env python3
"""Kontrola obrázků (AVIF s náhradou WebP, `srcset`/`sizes`) a předkomprese.

Pravidla jsou ve standardech `architektura-a-vykon.md` (Obrázky a média)
a `zakladni-pravidla.md` (Hranice infrastruktury — `.zst`, `.br`, `.gz`).

    python3 -I skills/web-uprava/scripts/kontrola_medii.py dist

Návratový kód 1 při porušení. Jen standardní knihovna.
"""

from __future__ import annotations

import argparse
import gzip
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bitmapy_html as bitmapy
from ikony_html import png_icons
from komprese_obsah import neshody

COMPRESS_EXT = frozenset(
    {".html", ".css", ".js", ".mjs", ".svg", ".json", ".xml", ".txt"}
    | {".webmanifest", ".map", ".ttf", ".otf", ".eot"}
)
OLD_BITMAP_EXT = frozenset({".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff"})
PRECOMPRESSED_EXT = (".zst", ".br", ".gz")
MIN_COMPRESS_BYTES = 128
MAX_REPORTED = 30


def _check_images(dist: Path) -> tuple[int, list[str]]:
    chyby: list[str] = []
    seen_issues: dict[str, set[str]] = {}
    html_files = sorted(dist.rglob("*.html"))
    for html_file in html_files:
        rel = html_file.relative_to(dist).as_posix()
        parser = bitmapy.BitmapParser()
        parser.feed(html_file.read_text("utf-8"))
        for src, reason in parser.findings:
            seen_issues.setdefault(f"{src}: {reason}", set()).add(rel)
        for src in bitmapy.missing_files(dist, html_file.parent, parser.urls):
            seen_issues.setdefault(f"{src}: {bitmapy.MISSING}", set()).add(rel)
        for src, pairs in parser.pairs:
            if bitmapy.bigger_avif(dist, html_file.parent, pairs):
                seen_issues.setdefault(f"{src}: {bitmapy.BIGGER}", set()).add(rel)
    for css_file in sorted(dist.rglob("*.css")):
        rel = css_file.relative_to(dist).as_posix()
        for block in bitmapy.css_blocks(css_file.read_text("utf-8")):
            for src, reason in bitmapy.css_block_findings(block):
                seen_issues.setdefault(f"{src}: {reason}", set()).add(rel)
            for src in bitmapy.missing_files(dist, css_file.parent, bitmapy.css_urls(block)):
                seen_issues.setdefault(f"{src}: {bitmapy.MISSING}", set()).add(rel)
            if bitmapy.bigger_avif(dist, css_file.parent, bitmapy.css_pairs(block)):
                seen_issues.setdefault(
                    f"{bitmapy.css_pairs(block)[0][0]}: {bitmapy.BIGGER}", set()
                ).add(rel)
    old = {p for p in dist.rglob("*") if p.suffix.lower() in OLD_BITMAP_EXT}
    icons = png_icons(dist)
    for path in sorted(p for p in old if p.resolve() not in icons):
        chyby.append(f"soubor {path.relative_to(dist).as_posix()}: {bitmapy.RULE}")
    for key in sorted(seen_issues):
        pages = sorted(seen_issues[key])
        sample = pages[0] if len(pages) == 1 else f"{pages[0]} (+{len(pages) - 1} dalších)"
        chyby.append(f"obrázek {key} ({sample})")
    return len(html_files), chyby


def _check_precompressed(dist: Path) -> tuple[int, list[str]]:
    chyby: list[str] = []
    checked = 0
    soubory: list[Path] = []
    for path in sorted(dist.rglob("*")):
        if not path.is_file():
            continue
        ext = path.suffix.lower()
        if ext not in COMPRESS_EXT:
            continue
        soubory.append(path)
        raw = path.read_bytes()
        if len(raw) < MIN_COMPRESS_BYTES:
            continue
        if len(gzip.compress(raw, compresslevel=6)) >= len(raw):
            continue
        checked += 1
        missing = [ce for ce in PRECOMPRESSED_EXT if not path.with_name(path.name + ce).is_file()]
        if missing:
            rel = path.relative_to(dist).as_posix()
            chyby.append(f"komprese {rel}: chybí {', '.join(missing)}")
    return checked, chyby + neshody(dist, soubory)


def check_dist(
    dist: Path, *, images: bool = True, precompressed: bool = True
) -> tuple[int, int, list[str]]:
    """Zkontroluje obrázky a předkomprimované varianty v `dist`."""
    if not dist.is_dir():
        return 0, 0, [f"adresář neexistuje: {dist}"]
    chyby: list[str] = []
    html_count = comp_count = 0
    if images:
        html_count, img_err = _check_images(dist)
        chyby.extend(img_err)
    if precompressed:
        comp_count, comp_err = _check_precompressed(dist)
        chyby.extend(comp_err)
    return html_count, comp_count, chyby


def main() -> int:
    """Vstupní bod CLI."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    parser.add_argument("dist", type=Path, help="adresář sestaveného webu")
    parser.add_argument("--jen-obrazky", action="store_true", help="kontrolovat jen obrázky")
    parser.add_argument("--jen-komprese", action="store_true", help="kontrolovat jen předkompresi")
    args = parser.parse_args()
    check_img = not args.jen_komprese
    check_comp = not args.jen_obrazky
    html_count, comp_count, chyby = check_dist(
        args.dist, images=check_img, precompressed=check_comp
    )
    for chyba in chyby[:MAX_REPORTED]:
        print(f"kontrola_medii: FAIL {chyba}", file=sys.stderr)
    if len(chyby) > MAX_REPORTED:
        print(
            f"kontrola_medii: FAIL … a dalších {len(chyby) - MAX_REPORTED} nálezů",
            file=sys.stderr,
        )
    if not chyby:
        print(f"kontrola_medii: PASS (HTML: {html_count}, komprimovatelných: {comp_count})")
    return 1 if chyby else 0


__all__ = ["check_dist", "main"]

if __name__ == "__main__":
    sys.exit(main())
