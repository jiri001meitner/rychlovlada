#!/usr/bin/env python3
"""Velikosti bitmap pro web: AVIF s náhradou WebP do img/opt/ a seznam do _data/obrazky.json.

Zpracuje každý obrázek /img/….webp, na který odkazují stránky, články a šablony.
Vyjde-li AVIF celkem (součet šířek) stejně velký nebo větší než WebP, AVIF se
nepoužije. Výstup se commituje; `--kontrola` jen ověří, že nic nechybí.

    python3 scripts/obrazky.py
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "img" / "opt"
DATA = ROOT / "_data" / "obrazky.json"
MAGICK = shutil.which("magick") or "/usr/bin/magick"
WIDTHS = (480, 640, 800, 1000, 1200, 1440, 1792)
QUALITY = {"avif": 42, "webp": 74}
REFERENCE = re.compile(r"""["'](/img/[^"'\n]+\.webp)["']""")


def used_images() -> list[str]:
    """Adresy obrázků ze stránek a článků (bez zakomentovaných řádků front matter)."""
    pages = [*ROOT.glob("*.html"), *(ROOT / "posts").glob("*.html"), *(ROOT / "_posts").glob("*")]
    found: set[str] = set()
    for page in pages:
        lines = page.read_text("utf-8").splitlines()
        text = "\n".join(line for line in lines if not line.lstrip().startswith("#"))
        found.update(REFERENCE.findall(text))
    return sorted(found)


def slug(url: str) -> str:
    """Krátké jméno souboru bez čárek a diakritiky."""
    plain = unicodedata.normalize("NFKD", Path(url).stem).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.lower())[:40].strip("-")


def convert(url: str) -> dict[str, object]:
    """Vyrobí všechny velikosti jednoho obrázku a vrátí jeho záznam."""
    source = ROOT / url.lstrip("/")
    command = [MAGICK, "identify", "-format", "%w %h", f"{source}[0]"]
    size = subprocess.run(command, check=True, capture_output=True, text=True).stdout
    width, height = map(int, size.split())
    widths = [w for w in WIDTHS if w < width] + [min(width, WIDTHS[-1])]
    total = dict.fromkeys(QUALITY, 0)
    for kind, quality in QUALITY.items():
        for item in widths:
            target = OUT / f"{slug(url)}-{item}.{kind}"
            options = ["-strip", "-resize", str(item), "-quality", str(quality)]
            subprocess.run([MAGICK, str(source), *options, str(target)], check=True)
            total[kind] += target.stat().st_size
    avif = total["avif"] < total["webp"]
    if not avif:
        for item in widths:
            (OUT / f"{slug(url)}-{item}.avif").unlink()
    name = f"/img/opt/{slug(url)}"
    return {"soubor": name, "sirky": widths, "sirka": width, "vyska": height, "avif": avif}


def main() -> int:
    """Vyrobí obrázky, nebo s --kontrola ověří jejich úplnost."""
    images = used_images()
    if "--kontrola" in sys.argv[1:]:
        known = json.loads(DATA.read_text("utf-8")) if DATA.exists() else {}
        missing = [url for url in images if url not in known]
        for url in missing:
            print(f"FAIL {url}: chybí velikosti, spusť python3 scripts/obrazky.py")
        return 1 if missing else 0
    names = {slug(url) for url in images}
    if len(names) != len(images):
        print("FAIL dva obrázky mají stejné zkrácené jméno")
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        records = dict(zip(images, pool.map(convert, images), strict=True))
    DATA.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", "utf-8")
    kept = {f"{Path(str(r['soubor'])).name}-{w}" for r in records.values() for w in r["sirky"]}
    for old in OUT.iterdir():
        if old.stem not in kept:
            old.unlink()
    for url, record in records.items():
        print(f"{'AVIF+WebP' if record['avif'] else 'jen WebP'} {url[:70]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
