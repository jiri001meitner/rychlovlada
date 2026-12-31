"""Pravidlo pro obrázky: bitmapy v AVIF s náhradou WebP (standard `architektura-a-vykon.md`).

Čte sestavené HTML a CSS, volá ho `kontrola_medii.py`. Jen standardní knihovna.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

SKIP_IMG_EXT = frozenset({".svg", ".ico"})
IGNORED_TAGS = ("script", "style", "template", "noscript")
RULE = "bitmapa musí být v AVIF s náhradou WebP"
BIGGER = "AVIF není menší než WebP, odeber ho a nech jen WebP"
WIDTHS = "AVIF a WebP nemají stejné velikosti v srcset"
MISSING = "soubor na webu chybí"
SMALL_WIDTH = 480
SMALL = f"chybí malá velikost pro mobil (nejvýš {SMALL_WIDTH}w)"
MARK_HTML = "data-bez-avif"  # sestavení porovnalo velikosti a AVIF vynechalo
MARK_CSS = "--bez-avif"
_W_DESC_RE = re.compile(r"\s\d+w(?:,|$)")
_CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_CSS_BLOCK_RE = re.compile(r"\{([^{}]*)\}")
_CSS_BITMAP_RE = re.compile(
    r"""[^"'()\s]+\.(avif|webp|png|jpe?g|gif|bmp|tiff?)(?:[?#][^"'()\s]*)?(?=["')\s])""",
    re.IGNORECASE,
)


def css_block_findings(block: str) -> list[tuple[str, str]]:
    """Bitmapy v jednom bloku CSS nebo v atributu `style`: potřebuje AVIF i WebP."""
    found = [(m[0], m[1].lower()) for m in _CSS_BITMAP_RE.finditer(block)]
    formats = {fmt for _, fmt in found}
    if not found or formats == {"avif", "webp"} or (formats == {"webp"} and MARK_CSS in block):
        return []
    wrong = next((url for url, fmt in found if fmt not in ("avif", "webp")), found[0][0])
    return [(wrong, f"pozadí v CSS: {RULE} (image-set)")]


def css_blocks(css: str) -> list[str]:
    """Nejvnitřnější bloky stylu bez komentářů."""
    return _CSS_BLOCK_RE.findall(_CSS_COMMENT_RE.sub("", css))


def css_pairs(block: str) -> list[tuple[str, str]]:
    """Dvojice (AVIF, WebP) v bloku CSS podle pořadí; jen když si počty odpovídají."""
    urls: dict[str, list[str]] = {"avif": [], "webp": []}
    for match in _CSS_BITMAP_RE.finditer(block):
        known = urls.get(match[1].lower())
        if known is not None and match[0] not in known:
            known.append(match[0])
    same = len(urls["avif"]) == len(urls["webp"])
    return list(zip(urls["avif"], urls["webp"], strict=True)) if same else []


def _by_width(srcset: str) -> dict[str, str]:
    parts = [part.split() for part in srcset.split(",") if part.strip()]
    return {(part[1] if len(part) > 1 else "1x"): part[0] for part in parts}


def bigger_avif(dist: Path, base: Path, pairs: list[tuple[str, str]]) -> bool:
    """Je AVIF celkem stejně velký nebo větší než WebP? Chybějící soubory se neporovnají."""
    total = {0: 0, 1: 0}
    for pair in pairs:
        files = [_local(dist, base, url) for url in pair]
        if not all(f.is_file() for f in files):
            return False
        for i, file in enumerate(files):
            total[i] += file.stat().st_size
    return bool(pairs) and total[0] >= total[1]


def missing_files(dist: Path, base: Path, urls: set[str]) -> list[str]:
    """Odkazované bitmapy z vlastního webu, které v sestaveném webu nejsou."""
    own = (url for url in urls if not urlparse(url).netloc and not url.startswith("data:"))
    return sorted(url for url in own if not _local(dist, base, url).is_file())


def css_urls(block: str) -> set[str]:
    """Adresy bitmap v bloku CSS."""
    return {m[0] for m in _CSS_BITMAP_RE.finditer(block)}


def _local(dist: Path, base: Path, url: str) -> Path:
    path = unquote(urlparse(url).path)
    return dist / path.lstrip("/") if path.startswith("/") else base / path


def _suffix(url: str) -> str:
    return Path(urlparse(url).path).suffix.lower()


def _srcset_suffixes(srcset: str) -> set[str]:
    return {_suffix(part.split()[0]) for part in srcset.split(",") if part.strip()}


def _is_avif(source: dict[str, str]) -> bool:
    return source.get("type", "").lower() == "image/avif" or _srcset_suffixes(
        source.get("srcset", "")
    ) == {".avif"}


class BitmapParser(HTMLParser):
    """Sbírá nálezy u rastrových `<img>`, `<picture>`, `<style>` a atributů `style`."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._in_picture = False
        self._ignored: list[str] = []
        self._sources: list[dict[str, str]] = []
        self.findings: list[tuple[str, str]] = []
        self.pairs: list[tuple[str, list[tuple[str, str]]]] = []
        self.urls: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Otevírací značka."""
        if tag in IGNORED_TAGS:
            self._ignored.append(tag)
            return
        if self._ignored:
            return
        amap = {k.lower(): (v or "").strip() for k, v in attrs}
        self._check_css(amap.get("style", "") + " ")
        if tag == "picture":
            self._in_picture = True
            self._sources = []
        elif tag == "source" and self._in_picture:
            self._sources.append(amap)
        elif tag == "img":
            self._check_img(amap)

    def handle_endtag(self, tag: str) -> None:
        """Uzavírací značka."""
        if tag in IGNORED_TAGS:
            if tag in self._ignored:
                self._ignored.remove(tag)
        elif tag == "picture":
            self._in_picture = False
            self._sources = []

    def handle_data(self, data: str) -> None:
        """Text; zajímá nás jen obsah `<style>`."""
        if self._ignored == ["style"]:
            for block in css_blocks(data):
                self._check_css(block)

    def _check_css(self, block: str) -> None:
        self.findings.extend(css_block_findings(block))
        self.urls |= css_urls(block)
        if pairs := css_pairs(block):
            self.pairs.append((pairs[0][0], pairs))

    def _check_img(self, attrs: dict[str, str]) -> None:
        src = attrs.get("src", "")
        if not src or src.startswith("data:") or _suffix(src) in SKIP_IMG_EXT:
            return
        sources = self._sources if self._in_picture else []
        srcset = attrs.get("srcset", "")
        if not srcset and not any(s.get("srcset") for s in sources):
            self.findings.append((src, "chybí srcset/sizes"))
        elif (_W_DESC_RE.search(srcset) and not attrs.get("sizes")) or any(
            _W_DESC_RE.search(s.get("srcset", "")) and not s.get("sizes") for s in sources
        ):
            self.findings.append((src, "chybí sizes u srcset s deskriptory w"))
        lists = [_by_width(s) for s in (srcset, *(s.get("srcset", "") for s in sources)) if s]
        self.urls |= {src} | {url for by_width in lists for url in by_width.values()}
        widths = [int(w[:-1]) for by_width in lists for w in by_width if w.endswith("w")]
        if widths and min(widths) > SMALL_WIDTH:
            self.findings.append((src, SMALL))
        # Prohlížeč bere první zdroj, který umí: AVIF musí být první a náhrada v <img> WebP.
        fallback = {_suffix(src)} | _srcset_suffixes(srcset)
        if MARK_HTML in attrs and not sources and fallback == {".webp"}:
            return
        if not sources or not _is_avif(sources[0]) or fallback != {".webp"}:
            self.findings.append((src, f"{RULE} (<picture>)"))
            return
        webp = [s.get("srcset", "") for s in sources[1:] if not _is_avif(s)] + [srcset, src]
        avif, rest = _by_width(sources[0].get("srcset", "")), _by_width(next(filter(None, webp)))
        if set(avif) != set(rest):
            self.findings.append((src, WIDTHS))
        self.pairs.append((src, [(avif[w], rest[w]) for w in avif if w in rest]))


__all__ = [
    "BIGGER",
    "MISSING",
    "RULE",
    "BitmapParser",
    "bigger_avif",
    "css_block_findings",
    "css_blocks",
    "css_pairs",
    "css_urls",
    "missing_files",
]
