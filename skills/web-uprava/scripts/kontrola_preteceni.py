#!/usr/bin/env python3
"""Kontrola přetékání do strany (standard pristupnost.md, přeformátování: interní pravidlo nad SC 1.4.10).

Na každé šířce od 320 do 3840 CSS px se nesmí do strany posouvat stránka ani žádná její část: tabulka,
karta, kontejner s `overflow-x: auto/scroll`. Výjimka je jen obsah, který dvourozměrné posouvání vyžaduje
(kód, mapa, graf), označený atributem `data-posun-x="<důvod>"`. Kontrola obsah stránky nevidí celý:
s nejhoršími daty (dlouhá jména, adresy) ji projekt volá z vlastního testu přes `nalezy(page)`
(vzor `skills/test-ui-vpn-manager/scripts/resp.py`).

Použití: kontrola_preteceni.py URL [URL …] [--widths 320,414,…] [--storage-state <soubor>]
Návratový kód 1 = nález.
"""
from __future__ import annotations

import argparse
import os
import sys

from kontrola_pisem import launch

WIDTHS = (320, 360, 414, 768, 1024, 1280, 1440, 1600, 1920, 2560, 3840)
# Prvky, které se posouvají do strany (nebo stránka), mimo označené výjimky a skryté prvky.
PRETEKA_JS = """() => {
  const out = []; const doc = document.documentElement;
  if (doc.scrollWidth > doc.clientWidth) out.push(`stránka se posouvá do strany o ${doc.scrollWidth - doc.clientWidth}px`);
  for (const el of document.body.querySelectorAll('*')) {
    if (el.scrollWidth <= el.clientWidth + 1 || !el.getClientRects().length) continue;
    if (!['auto', 'scroll'].includes(getComputedStyle(el).overflowX)) continue;
    if (el.closest('[data-posun-x]')) continue;
    const name = el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (el.classList.length ? '.' + [...el.classList].join('.') : '');
    out.push(`${name} se posouvá do strany o ${el.scrollWidth - el.clientWidth}px`);
  }
  return out; }"""


def nalezy(page) -> list[str]:
    """Nálezy přetékání na aktuálně otevřené stránce (pro testy projektů)."""
    return page.evaluate(PRETEKA_JS)


def run(urls, widths=WIDTHS, context_kwargs=None, setup=None, prepare=None) -> list[str]:
    """Vrátí seznam nálezů (prázdný = PASS). setup(page) může přidat routy, prepare(page) data nebo přihlášení."""
    from playwright.sync_api import sync_playwright
    errors: list[str] = []
    with sync_playwright() as pw:
        browser = launch(pw, dict(os.environ))
        for url in urls:
            for width in widths:
                context = browser.new_context(viewport={"width": width, "height": 900}, **(context_kwargs or {}))
                page = context.new_page()
                if setup:
                    setup(page)
                page.goto(url, wait_until="load")
                if prepare:
                    prepare(page)
                page.wait_for_timeout(300)
                found = [f"{url} @ {width}px: {n}" for n in nalezy(page)]
                print(("FAIL " if found else "OK   ") + f"{url} @ {width}px")
                errors += found
                context.close()
        browser.close()
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("urls", nargs="+")
    parser.add_argument("--widths", default=",".join(map(str, WIDTHS)), help="šířky v CSS px, oddělené čárkou")
    parser.add_argument("--storage-state", help="přihlášená relace (Playwright storageState JSON)")
    args = parser.parse_args()
    errors = run(args.urls, [int(w) for w in args.widths.split(",") if w.strip()],
                 context_kwargs={"storage_state": args.storage_state} if args.storage_state else None)
    for error in errors:
        print("  " + error)
    print(f"kontrola_preteceni: {'FAIL' if errors else 'PASS'} ({len(errors)} nálezů)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
