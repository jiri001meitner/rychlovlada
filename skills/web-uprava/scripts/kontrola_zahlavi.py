#!/usr/bin/env python3
"""Záhlaví a zápatí stojí na všech stránkách webu na stejném místě (standard architektura-a-vykon.md).

Při přechodu mezi stránkami nesmí záhlaví uskočit: stránka s jinou šířkou obsahu ani krátká stránka
bez posuvníku (bez `scrollbar-gutter: stable`) ho nesmí posunout. Porovnává se poloha a šířka záhlaví,
zápatí a týchž odkazů záhlaví mezi stránkami stejného jazyka, se skutečnými posuvníky prohlížeče.

Použití: kontrola_zahlavi.py URL URL [URL …] [--widths 320,1280,…] [--storage-state <soubor>]
Návratový kód 1 = nález.
"""
from __future__ import annotations

import argparse
import os
import sys

from kontrola_pisem import launch

WIDTHS = (320, 390, 768, 1280, 1440, 1920, 2560)
# Vysoké okno: krátká stránka v něm nemá posuvník, dlouhá ano.
HEIGHT = 1200
TOLERANCE = 1
POLOHA_JS = """() => {
  const vnejsi = (s) => [...document.querySelectorAll(s)].find((e) => !e.closest('main, article, dialog') && e.getClientRects().length);
  const hlava = vnejsi('header, [role="banner"]') || vnejsi('nav'); const pata = vnejsi('footer, [role="contentinfo"]');
  const mista = {}; const misto = (jmeno, e, sY) => {
    const r = e.getBoundingClientRect(); mista[jmeno] ??= [r.x, sY ? r.y + scrollY : 0, r.width]; };
  if (hlava) {
    misto('záhlaví', hlava, true);
    for (const a of hlava.querySelectorAll('a[href]')) {
      if (a.checkVisibility({visibilityProperty: true, opacityProperty: true}) && a.getBoundingClientRect().right > 0)
        misto(`odkaz „${(a.textContent.trim() || a.getAttribute('aria-label') || a.pathname).replace(/\\s+/g, ' ')}“`, a, true);
    }
  }
  if (pata) misto('zápatí', pata, false);
  return {jazyk: document.documentElement.lang, hlava: Boolean(hlava), mista}; }"""

Mista = dict[str, list[float]]


def rozdily(vzor: Mista, mista: Mista) -> list[str]:
    """Prvky, které jsou na obou stránkách, ale jinde nebo jinak široké."""
    nalezy = []
    for jmeno, ocekavane in vzor.items():
        skutecne = mista.get(jmeno)
        if skutecne and any(abs(a - b) > TOLERANCE for a, b in zip(ocekavane, skutecne)):
            popis = " → ".join("x {:.0f}, y {:.0f}, šířka {:.0f}".format(*m) for m in (ocekavane, skutecne))
            nalezy.append(f"{jmeno}: {popis}")
    return nalezy


def porovnej(stranky: list[tuple[str, dict]]) -> list[str]:
    """Porovná každou stránku s první stránkou téhož jazyka."""
    vzory: dict[str, tuple[str, Mista]] = {}
    nalezy = []
    for url, stav in stranky:
        if not stav["hlava"]:
            continue
        vzor_url, vzor = vzory.setdefault(stav["jazyk"], (url, stav["mista"]))
        nalezy += [f"{url} proti {vzor_url}: {r}" for r in rozdily(vzor, stav["mista"])]
    return nalezy


def run(urls: list[str], widths=WIDTHS, context_kwargs: dict | None = None) -> list[str]:
    """Vrátí seznam nálezů (prázdný = PASS)."""
    from playwright.sync_api import sync_playwright
    errors: list[str] = []
    with sync_playwright() as pw:
        browser = launch(pw, dict(os.environ), ignore_default_args=["--hide-scrollbars"])
        for width in widths:
            context = browser.new_context(viewport={"width": width, "height": HEIGHT}, reduced_motion="reduce",
                                          **(context_kwargs or {}))
            page = context.new_page()
            stranky = []
            for url in urls:
                page.goto(url, wait_until="load")
                page.evaluate("document.fonts.ready.then(() => true)")
                stranky.append((url, page.evaluate(POLOHA_JS)))
            found = [f"@ {width}px {n}" for n in porovnej(stranky)]
            if not any(stav["hlava"] for _, stav in stranky):
                found.append(f"@ {width}px: na žádné stránce není viditelné záhlaví (<header> ani <nav> mimo <main>)")
            print(f"{'FAIL' if found else 'OK  '} záhlaví na {len(urls)} stránkách @ {width}px")
            errors += found
            context.close()
        browser.close()
    return errors


def main() -> int:
    """Vstupní bod."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("urls", nargs="+")
    parser.add_argument("--widths", default=",".join(map(str, WIDTHS)), help="šířky v CSS px, oddělené čárkou")
    parser.add_argument("--storage-state", help="přihlášená relace (Playwright storageState JSON)")
    args = parser.parse_args()
    errors = run(args.urls, [int(w) for w in args.widths.split(",") if w.strip()],
                 {"storage_state": args.storage_state} if args.storage_state else None)
    for error in errors:
        print("  " + error)
    print(f"kontrola_zahlavi: {'FAIL' if errors else 'PASS'} ({len(errors)} nálezů)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
