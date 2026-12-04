#!/usr/bin/env python3
"""Kontrola původu zdrojů stránky (standard bezpecnost.md: zákaz externích CDN).

Načte stránky v Chromiu, posune je až dolů (líně načítané zdroje) a vyhodnotí každý požadavek:
- kód (skript, styl, písmo, worker) z cizího původu = FAIL, ledaže jde o vlastní CDN
  (--allow-origin) nebo o výslovně schválenou službu z faktů projektu (--allow-service),
- jiný požadavek na třetí stranu, která není schválená = FAIL,
- CAPTCHA služba třetí strany (reCAPTCHA, hCaptcha, Turnstile …) = FAIL vždy.

Použití:
  kontrola_puvodu.py URL [URL …] [--allow-origin https://cdn.example.cz] [--allow-service https://js.stripe.com]
Projekty s přihlášením volají run() z vlastního obalu (vzor: skill test-ui-vpn-manager, puvod.py).
Návratový kód 1 = nález.
"""
from __future__ import annotations

import argparse
import os
import re
import sys

from kontrola_pisem import launch
from pisma_mereni import origin

CODE_TYPES = {"script", "stylesheet", "font", "worker", "sharedworker", "serviceworker"}
CODE_FILE = re.compile(r"\.(m?js|css|woff2?|ttf|otf)(\?|#|$)", re.IGNORECASE)
# CAPTCHA služby třetích stran jsou zakázané bez výjimky (bezpecnost.md), ani --allow-service je nepovolí.
CAPTCHA = re.compile(r"(google\.com|gstatic\.com|recaptcha\.net)/recaptcha|(^|[/.])(hcaptcha\.com|challenges\.cloudflare\.com"
                     r"|friendlycaptcha\.(com|eu)|frcapi\.com|captcha\.eu|mtcaptcha\.com|arkoselabs\.com|funcaptcha\.com)", re.IGNORECASE)
SCROLL_JS = """async () => { for (let y = 0; y < document.body.scrollHeight; y += innerHeight) {
  scrollTo(0, y); await new Promise(r => setTimeout(r, 150)); } scrollTo(0, 0); }"""


def classify(rtype: str, url: str, page: str, own: set[str], services: set[str]) -> str | None:
    """Popis nálezu pro jeden požadavek, nebo None."""
    if url.split(":", 1)[0] in {"data", "blob", "about", "chrome-extension"}:
        return None
    if CAPTCHA.search(url.split("://", 1)[-1]):
        return f"zakázaná CAPTCHA služba třetí strany: {url}"
    source = origin(url)
    if source == origin(page) or source in own:
        return None
    if source in services:
        return None
    if rtype in CODE_TYPES or CODE_FILE.search(url):
        return f"kód z cizího původu ({rtype}): {url}"
    return f"požadavek na neschválenou třetí stranu ({rtype}): {url}"


def run(urls, own=(), services=(), context_kwargs=None, setup=None, prepare=None) -> list[str]:
    """Vrátí seznam nálezů (prázdný = PASS). setup(page) může přidat routy, prepare(page) přihlásit apod."""
    from playwright.sync_api import sync_playwright
    own_set = {o.strip().rstrip("/").lower() for o in own if o.strip()}
    service_set = {s.strip().rstrip("/").lower() for s in services if s.strip()}
    errors: list[str] = []
    with sync_playwright() as pw:
        browser = launch(pw, dict(os.environ))
        for url in urls:
            context = browser.new_context(**(context_kwargs or {}))
            page = context.new_page()
            seen: list[tuple[str, str]] = []
            page.on("request", lambda r, s=seen: s.append((r.resource_type, r.url)))
            if setup:
                setup(page)
            page.goto(url)
            if prepare:
                prepare(page)
            page.evaluate(SCROLL_JS)
            page.wait_for_timeout(1500)
            found = sorted({f"{url}: {m}" for t, u in seen if (m := classify(t, u, url, own_set, service_set))})
            print(("FAIL " if found else "OK   ") + url)
            errors += found
            context.close()
        browser.close()
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("urls", nargs="+")
    parser.add_argument("--allow-origin", default="", help="vlastní CDN z faktů projektu, oddělené čárkou")
    parser.add_argument("--allow-service", default="", help="schválené služby z faktů projektu, oddělené čárkou")
    parser.add_argument("--storage-state", help="přihlášená relace (Playwright storageState JSON)")
    args = parser.parse_args()
    errors = run(args.urls, args.allow_origin.split(","), args.allow_service.split(","),
                 context_kwargs={"storage_state": args.storage_state} if args.storage_state else None)
    for error in errors:
        print("  " + error)
    print(f"{len(errors)} nálezů")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
