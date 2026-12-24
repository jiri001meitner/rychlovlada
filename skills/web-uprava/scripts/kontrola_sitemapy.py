#!/usr/bin/env python3
"""Kontrola `<lastmod>` v XML sitemapách sestaveného webu.

Pravidla jsou ve standardu seo.md (oddíl Procházení a indexace). Kontroluje:
- platný W3C Datetime (`YYYY-MM-DD` nebo `YYYY-MM-DDThh:mm:ssTZD` s `Z`/`±hh:mm`),
- `<lastmod>` není v budoucnosti,
- žádný hromadný čas buildu/checkoutu (≥ 80 % URL v okně 60 s s časovou složkou),
- shodu `<lastmod>` s `dateModified` v JSON-LD na stránce,
- konzistenci `<lastmod>` v `<sitemapindex>` vůči dílčí sitemapě.

    python3 -I skills/web-uprava/scripts/kontrola_sitemapy.py dist

Návratový kód 1 při porušení. Jen standardní knihovna.
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType
from urllib.parse import urlparse
from xml.etree import ElementTree as ET


def _load_sibling(name: str) -> ModuleType:
    path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Nelze načíst modul {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


_llms = _load_sibling("llms_soubory")
_data = _load_sibling("sitemapa_data")
soubor_pro_url = _llms.soubor_pro_url
CheckContext = _data.CheckContext
ParsedDate = _data.ParsedDate
as_utc_sort_key = _data.as_utc_sort_key
check_clusters = _data.check_clusters
dates_match = _data.dates_match
is_future = _data.is_future
jsonld_date_modified = _data.jsonld_date_modified
parse_w3c_datetime = _data.parse_w3c_datetime
tag_name = _data.tag_name


def _child_text(parent: ET.Element, name: str) -> str:
    return next((c.text.strip() for c in parent if tag_name(c) == name and c.text), "")


def _check_jsonld(
    mapa: Path, ctx: CheckContext, loc: str, lastmod: ParsedDate | None
) -> None:
    html = soubor_pro_url(ctx.dist, loc)
    if html is None or not html.is_file():
        return
    for dm_raw in jsonld_date_modified(html):
        dm = parse_w3c_datetime(dm_raw)
        if dm is None:
            continue
        if lastmod is None:
            ctx.chyby.append(f"{mapa.name}: {loc} nemá <lastmod>, ale JSON-LD má {dm_raw}")
        elif not dates_match(lastmod, dm):
            ctx.chyby.append(f"{mapa.name}: {loc} má <lastmod> {lastmod.raw} != JSON-LD {dm_raw}")


def _parse_entry(
    mapa: Path, child: ET.Element, ctx: CheckContext
) -> tuple[str, ParsedDate | None]:
    loc = _child_text(child, "loc")
    lm_raw = _child_text(child, "lastmod")
    if not lm_raw:
        return loc, None
    lm = parse_w3c_datetime(lm_raw)
    if lm is None:
        ctx.chyby.append(f"{mapa.name}: neplatný W3C Datetime '{lm_raw}' u {loc}")
        return loc, None
    if is_future(lm, ctx.now_utc, ctx.today_local):
        ctx.chyby.append(f"{mapa.name}: <lastmod> v budoucnosti '{lm_raw}' u {loc}")
        return loc, None
    return loc, lm


def _check_urlset(mapa: Path, root: ET.Element, ctx: CheckContext) -> tuple[int, list[ParsedDate]]:
    parsed_list: list[ParsedDate] = []
    urls_checked = 0
    for child in root:
        if tag_name(child) != "url":
            continue
        loc, lm = _parse_entry(mapa, child, ctx)
        if not loc:
            ctx.chyby.append(f"{mapa.name}: položka <url> bez <loc>")
            continue
        urls_checked += 1
        if lm is not None:
            parsed_list.append(lm)
        _check_jsonld(mapa, ctx, loc, lm)
    check_clusters(parsed_list, ctx)
    return urls_checked, parsed_list


def _check_index(
    mapa: Path, root: ET.Element, sub_dates: dict[str, list[ParsedDate]], ctx: CheckContext
) -> None:
    for child in root:
        if tag_name(child) != "sitemap":
            continue
        loc, lm = _parse_entry(mapa, child, ctx)
        if lm is None:
            continue
        name = Path(urlparse(loc).path).name
        if not ((ctx.dist / name).is_file() and name in sub_dates):
            continue
        dates = sub_dates[name]
        if not dates:
            ctx.chyby.append(f"{mapa.name}: {name} má <lastmod> {lm.raw}, ale dílčí sitemap žádný")
            continue
        max_sub = max(dates, key=as_utc_sort_key)
        if is_future(lm, as_utc_sort_key(max_sub), max_sub.local_date) and not dates_match(
            lm, max_sub
        ):
            ctx.chyby.append(
                f"{mapa.name}: {name} má <lastmod> {lm.raw} novější než maximum ({max_sub.raw})"
            )


def check_dist(dist: Path) -> tuple[int, int, list[str], list[str]]:
    """Zkontroluje všechny soubory `sitemap*.xml` v `dist`."""
    mapy = sorted(dist.glob("sitemap*.xml"))
    if not mapy:
        return 0, 0, ["sitemap*.xml chybí v sestaveném webu"], []
    ctx = CheckContext(dist, datetime.now(UTC), datetime.now().astimezone().date(), [], [])
    sub_dates: dict[str, list[ParsedDate]] = {}
    indexes: list[tuple[Path, ET.Element]] = []
    total_urls = total_lm = 0
    for mapa in mapy:
        try:
            root = ET.fromstring(mapa.read_text("utf-8"))
        except ET.ParseError as exc:
            ctx.chyby.append(f"{mapa.name}: neplatné XML ({exc})")
            continue
        if tag_name(root) == "urlset":
            u_cnt, dates = _check_urlset(mapa, root, ctx)
            sub_dates[mapa.name] = dates
            total_urls += u_cnt
            total_lm += len(dates)
        elif tag_name(root) == "sitemapindex":
            indexes.append((mapa, root))
    for mapa, root in indexes:
        _check_index(mapa, root, sub_dates, ctx)
    return total_urls, total_lm, ctx.chyby, ctx.varovani


def main() -> int:
    """Vstupní bod CLI."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    parser.add_argument("dist", type=Path, help="adresář sestaveného webu")
    args = parser.parse_args()
    total_urls, total_lm, chyby, varovani = check_dist(args.dist)
    for var in varovani:
        print(f"kontrola_sitemapy: VAROVÁNÍ {var}")
    for chyba in chyby:
        print(f"kontrola_sitemapy: FAIL {chyba}", file=sys.stderr)
    if not chyby:
        print(f"kontrola_sitemapy: PASS (URL: {total_urls}, s <lastmod>: {total_lm})")
    return 1 if chyby else 0


__all__ = ["check_dist", "main", "parse_w3c_datetime"]

if __name__ == "__main__":
    sys.exit(main())
