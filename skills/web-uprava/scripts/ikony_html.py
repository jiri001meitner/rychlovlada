"""Ikony webu, na které se nevztahuje zákaz PNG (standard `architektura-a-vykon.md`).

Ikonu na plochu si stahuje systém, ne stránka: `apple-touch-icon` ve WebP není
doložený a manifest potřebuje náhradu v PNG. Jen standardní knihovna.
"""

from __future__ import annotations

import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse


class _IconParser(HTMLParser):
    """Sbírá adresy z `<link rel="icon">` a `<link rel="apple-touch-icon">`."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.urls: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Otevírací značka."""
        amap = {k: v or "" for k, v in attrs}
        rel = amap.get("rel", "").lower().split()
        if tag == "link" and any(r == "icon" or r.startswith("apple-touch-icon") for r in rel):
            self.urls.add(amap.get("href", ""))


def _manifest_icons(manifest: Path) -> list[str]:
    try:
        data = json.loads(manifest.read_text("utf-8"))
    except (OSError, ValueError):
        return []
    icons = data.get("icons", []) if isinstance(data, dict) else []
    return [str(i.get("src", "")) for i in icons if isinstance(i, dict)]


def _local(dist: Path, base: Path, url: str) -> Path:
    path = unquote(urlparse(url).path)
    return (dist / path.lstrip("/") if path.startswith("/") else base / path).resolve()


def png_icons(dist: Path) -> set[Path]:
    """Soubory PNG, které stránka nebo manifest skutečně uvádí jako ikonu webu."""
    found: set[Path] = set()
    for page in dist.rglob("*.html"):
        parser = _IconParser()
        parser.feed(page.read_text("utf-8"))
        found |= {_local(dist, page.parent, url) for url in parser.urls}
    for manifest in (*dist.rglob("*.webmanifest"), *dist.rglob("manifest.json")):
        found |= {_local(dist, manifest.parent, url) for url in _manifest_icons(manifest)}
    return {path for path in found if path.suffix.lower() == ".png"}


__all__ = ["png_icons"]
