#!/usr/bin/env python3
"""Kontrola responzivních obrázků (`srcset`/`sizes`, AVIF/WebP) a předkomprese.

Pravidla jsou ve standardech `architektura-a-vykon.md` (Obrázky a média)
a `zakladni-pravidla.md` (Hranice infrastruktury — `.zst`, `.br`, `.gz`).

    python3 -I skills/web-uprava/scripts/kontrola_medii.py dist

Návratový kód 1 při porušení. Jen standardní knihovna.
"""

from __future__ import annotations

import argparse
import gzip
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))

from komprese_obsah import neshody

COMPRESS_EXT = frozenset(
    {".html", ".css", ".js", ".mjs", ".svg", ".json", ".xml", ".txt"}
    | {".webmanifest", ".map", ".ttf", ".otf", ".eot"}
)
PRECOMPRESSED_EXT = (".zst", ".br", ".gz")
MODERN_IMG_EXT = frozenset({".avif", ".webp"})
SKIP_IMG_EXT = frozenset({".svg", ".ico"})
MIN_COMPRESS_BYTES = 128
MAX_REPORTED = 30
_W_DESC_RE = re.compile(r"\s\d+w(?:,|$)")


class _PictureImgParser(HTMLParser):
    """Sbírá rastrové `<img>` a zjišťuje, zda jsou v `<picture>` se zdroji."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._in_picture = False
        self._in_ignored = 0
        self._pic_sources: list[dict[str, str]] = []
        self.findings: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        lower = tag.lower()
        if lower in ("script", "style", "template", "noscript"):
            self._in_ignored += 1
            return
        if self._in_ignored:
            return
        amap = {k.lower(): (v or "").strip() for k, v in attrs}
        if lower == "picture":
            self._in_picture = True
            self._pic_sources = []
        elif lower == "source" and self._in_picture:
            self._pic_sources.append(amap)
        elif lower == "img":
            self._check_img(amap)

    def handle_endtag(self, tag: str) -> None:
        lower = tag.lower()
        if lower in ("script", "style", "template", "noscript") and self._in_ignored:
            self._in_ignored -= 1
            return
        if lower == "picture":
            self._in_picture = False
            self._pic_sources = []

    def _check_img(self, attrs: dict[str, str]) -> None:
        src = attrs.get("src", "")
        if not src or src.startswith("data:"):
            return
        ext = Path(urlparse(src).path).suffix.lower()
        if ext in SKIP_IMG_EXT:
            return
        img_srcset = attrs.get("srcset", "")
        img_sizes = attrs.get("sizes", "")
        sources = self._pic_sources if self._in_picture else []
        pic_srcsets = [s.get("srcset", "") for s in sources if s.get("srcset")]
        all_srcsets = ([img_srcset] if img_srcset else []) + pic_srcsets
        if not all_srcsets:
            self.findings.append((src, "chybí srcset/sizes"))
            return
        w_sources = [s for s in sources if _W_DESC_RE.search(s.get("srcset", ""))]
        needs_img_sizes = bool(_W_DESC_RE.search(img_srcset))
        if (needs_img_sizes and not img_sizes) or any(not s.get("sizes") for s in w_sources):
            self.findings.append((src, "chybí sizes u srcset s deskriptory w"))
        has_modern = ext in MODERN_IMG_EXT or any(
            s.get("type", "").lower() in ("image/avif", "image/webp") for s in sources
        )
        if not has_modern:
            self.findings.append((src, "chybí AVIF nebo WebP varianta"))


def _check_images(dist: Path) -> tuple[int, list[str]]:
    chyby: list[str] = []
    seen_issues: dict[str, set[str]] = {}
    html_files = sorted(dist.rglob("*.html"))
    for html_file in html_files:
        rel = html_file.relative_to(dist).as_posix()
        parser = _PictureImgParser()
        parser.feed(html_file.read_text("utf-8"))
        for src, reason in parser.findings:
            key = f"{src}: {reason}"
            seen_issues.setdefault(key, set()).add(rel)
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
