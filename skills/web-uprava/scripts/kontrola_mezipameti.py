#!/usr/bin/env python3
"""Mezipaměť obrázků na nasazeném webu: hlavičky a blikání po obnovení stránky.

Obrázek s otiskem v adrese (`?v=…`, `/_astro/`) musí mít `immutable`, tentýž
bez otisku `no-cache` s ETagem a odpovědí 304. Po obnovení stránky musí být
viditelné obrázky hotové hned: s ověřováním přes ETag prohlížeč vykreslí
stránku bez nich a problikne jejich popis. Jen proti skutečnému serveru.
"""

from __future__ import annotations

import argparse
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

from playwright.sync_api import APIRequestContext, Page, sync_playwright

JADRA = ("firefox", "chromium")
OBNOVENI = 3
MERENI_MS = 400
NEJVYS_STRANEK = 8
MISTA = (0, 0.5)
# I zlomek pixelu se po zaokrouhlení ukáže jako poskočení o celý pixel.
POSUN_PX = 0.05
# Stav se čte hned po vykreslení snímku (zpráva odeslaná z requestAnimationFrame).
MERIC = f"""(() => {{
  const snimky = (window.__snimky = []);
  const polohy = new Map();
  const posuny = (window.__posuny = []);
  const videt = (i) => {{
    const r = i.getBoundingClientRect();
    return r.width > 40 && r.height > 20 && r.top < innerHeight && r.bottom > 0;
  }};
  const kanal = new MessageChannel();
  const obrazky = () => [...document.images].filter((i) =>
    (i.currentSrc.startsWith(location.origin) || i.getAttribute('src')?.startsWith('/')) && videt(i));
  const zmerit = () => {{
    // Dokud se HTML čte, řádky mřížky teprve přibývají; to není posun obrázku.
    if (document.readyState === 'loading') return;
    for (const i of obrazky()) {{
      const y = i.getBoundingClientRect().top + scrollY;
      const rozdil = y - (polohy.get(i) ?? y);
      if (Math.abs(rozdil) > {POSUN_PX}) posuny.push(`${{i.getAttribute('src')}} o ${{rozdil.toFixed(2)}} px`);
      polohy.set(i, y);
    }}
  }};
  const zapsat = () => {{
    zmerit();
    const vse = obrazky();
    if (vse.length) snimky.push(vse.filter((i) => !i.complete || !i.naturalWidth)
      .map((i) => i.getAttribute('src')));
  }};
  kanal.port1.onmessage = zapsat;
  // ResizeObserver běží po všech requestAnimationFrame těsně před vykreslením:
  // měří se to, co návštěvník uvidí, ne mezistav uvnitř snímku.
  const sonda = document.createElement('div');
  sonda.style.cssText = 'position:fixed;visibility:hidden;height:1px;width:1px';
  new ResizeObserver(zmerit).observe(sonda);
  const krok = () => {{
    if (!sonda.isConnected) document.documentElement.append(sonda);
    sonda.style.width = sonda.style.width === '1px' ? '2px' : '1px';
    kanal.port2.postMessage(0);
    if (performance.now() < {MERENI_MS}) requestAnimationFrame(krok);
  }};
  requestAnimationFrame(krok);
}})()"""
ADRESY = """() => [...new Set([...document.images].map((i) => i.currentSrc)
  .filter((a) => a.startsWith(location.origin)))]"""


def ma_otisk(adresa: str) -> bool:
    """Má adresa otisk obsahu?"""
    casti = urlsplit(adresa)
    return casti.path.startswith("/_astro/") or casti.query.startswith("v=")


def hlavicky(http: APIRequestContext, adresa: str) -> list[str]:
    """Nálezy v hlavičkách jednoho obrázku."""
    nalezy = []
    if not ma_otisk(adresa):
        # Otisk v názvu souboru (`nazev.<otisk>.avif`) pozná trvalá mezipaměť.
        pamet = http.head(adresa).headers.get("cache-control", "")
        return [] if "immutable" in pamet else [f"{adresa}: adresa bez otisku ({pamet or 'nic'})"]
    pamet = http.head(adresa).headers.get("cache-control", "")
    if "immutable" not in pamet:
        nalezy.append(f"{adresa}: chybí immutable, server posílá „{pamet or 'nic'}“")
    if "?v=" in adresa:
        stala = adresa.split("?", 1)[0]
        odpoved = http.head(stala)
        etag = odpoved.headers.get("etag", "")
        if "no-cache" not in odpoved.headers.get("cache-control", ""):
            nalezy.append(f"{stala}: stálá adresa bez otisku musí mít no-cache")
        if not etag or http.head(stala, headers={"If-None-Match": etag}).status != 304:
            nalezy.append(f"{stala}: ověření přes ETag nevrací 304")
    return nalezy


def blikani(stranka: Page, adresa: str, misto: float) -> list[str]:
    """Nález, když po většině obnovení viditelné obrázky chybí nebo se pohnou.

    `misto` je poloha na stránce (0 = nahoře, 1 = dole): líné obrázky níž na
    stránce se chovají jinak než první řada.
    """
    stranka.evaluate("(m) => scrollTo(0, m * document.documentElement.scrollHeight)", misto)
    stranka.wait_for_timeout(MERENI_MS)
    spatne: list[str] = []
    posuny: list[str] = []
    pocet = posunute = 0
    for _ in range(OBNOVENI):
        stranka.reload(wait_until="load")
        stranka.wait_for_timeout(MERENI_MS)
        prazdne = [s for s in stranka.evaluate("window.__snimky") if s]
        if prazdne:
            pocet += 1
            spatne = prazdne[-1]
        if posun := stranka.evaluate("window.__posuny"):
            posunute += 1
            posuny = posun
    nalezy = []
    for kolik, co, priklad in ((pocet, "probliknou", spatne), (posunute, "poskočí", posuny)):
        if kolik * 2 > OBNOVENI:
            kde = f"{kolik}/{OBNOVENI}, místo {misto:.0%}"
            nalezy.append(f"{adresa}: obrázky po obnovení {co} ({kde}), např. {priklad[0]}")
    return nalezy


def ze_sitemapy(web: str) -> list[str]:
    """Úvod a rovnoměrný výběr stránek ze sitemapy, na adrese zkoušeného webu."""
    with sync_playwright() as pw:
        http = pw.request.new_context(base_url=web)
        fronta, cesty = ["/sitemap-index.xml", "/sitemap.xml"], ["/"]
        while fronta:
            odpoved = http.get(fronta.pop(0))
            for loc in re.findall(r"<loc>([^<]+)</loc>", odpoved.text() if odpoved.ok else ""):
                cesta = urlsplit(loc).path or "/"
                cil = fronta if cesta.endswith(".xml") else cesty
                if cesta not in cil:
                    cil.append(cesta)
        http.dispose()
    krok = max(1, -(-len(cesty) // NEJVYS_STRANEK))
    return [web.rstrip("/") + cesta for cesta in cesty[::krok]]


def jadro(jmeno: str, adresy: list[str]) -> list[str]:
    """Nálezy jednoho prohlížeče; hlavičky ověřuje jen první."""
    nalezy: list[str] = []
    with sync_playwright() as pw:
        prohlizec = getattr(pw, jmeno).launch()
        stranka = prohlizec.new_page(viewport={"width": 1600, "height": 1000})
        stranka.add_init_script(MERIC)
        overene: set[str] = set()
        for adresa in adresy:
            odpoved = stranka.goto(adresa, wait_until="load")
            if odpoved is None or not odpoved.ok:
                nalezy.append(f"{adresa}: stránka se nenačetla")
                continue
            stranka.wait_for_timeout(MERENI_MS)
            if jmeno == JADRA[0]:
                for obrazek in set(stranka.evaluate(ADRESY)) - overene:
                    overene.add(obrazek)
                    nalezy += hlavicky(stranka.request, obrazek)
            for misto in MISTA:
                nalezy += [f"{jmeno}: {n}" for n in blikani(stranka, adresa, misto)]
        prohlizec.close()
    return nalezy


def main() -> int:
    """Vypíše nálezy; 0 = bez nálezu, 1 = nález."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    parser.add_argument("url", nargs="+", help="web (stránky ze sitemapy), nebo výčet stránek")
    args = parser.parse_args()
    web = args.url[0]
    adresy = (
        ze_sitemapy(web) if len(args.url) == 1 and urlsplit(web).path in ("", "/") else args.url
    )
    with ThreadPoolExecutor(len(JADRA)) as vlakna:
        nalezy = [n for v in vlakna.map(lambda j: jadro(j, adresy), JADRA) for n in v]
    for nalez in nalezy:
        print(f"kontrola_mezipameti: FAIL {nalez}")
    print(f"kontrola_mezipameti: {'FAIL' if nalezy else 'PASS'} ({len(adresy)} stránek)")
    return 1 if nalezy else 0


if __name__ == "__main__":
    sys.exit(main())
