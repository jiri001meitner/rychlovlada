#!/usr/bin/env python3
"""Kontrola písem webu ve dvou variantách (standard architektura-a-vykon.md, oddíl Fonty).

A) Písma povolená: každý text má písmo ze souboru webu (systémové smí být jen záloha),
   každé písmo jde z původu stránky (žádné Google Fonts ani jiná cizí
   služba), určená písma se načtou (žádný neúspěšný požadavek, document.fonts
   „loaded“) a text, který je určuje, se jimi skutečně vykreslí (CDP, ne vypočtený styl).
B) Písma zablokovaná: náhradní písmo nerozbije vzhled (žádný nový vodorovný posuv
   ani nově oříznutý text oproti variantě A). Snímky obou variant jdou do --out.

Použití:
  kontrola_pisem.py URL [URL …] --expect "Archivo,Martian Mono"
                    [--widths 360,1440] [--schemes light,dark] [--out DIR] [--wait SELEKTOR]
Projekty s přihlášením volají run() z vlastního obalu (vzor: skill test-ui-vpn-manager, pisma.py).
Návratový kód 1 = některá kontrola selhala.
"""
from __future__ import annotations

import argparse
import os
import pathlib
import re
import sys
import tempfile

from pisma_mereni import FONT_FILE, foreign_font, measure, norm


def default_setup(page, block_fonts: bool) -> None:
    if block_fonts:
        page.route("**/*", lambda route, request=None: route.abort()
                   if route.request.resource_type == "font" or FONT_FILE.search(route.request.url)
                   else route.continue_())


def clean_font_env(tmp: pathlib.Path) -> dict:
    """Prostředí bez uživatelských fontů (~/.local/share/fonts, ~/.fonts).

    Písma značky nainstalovaná na stroji vývojáře by jinak zakryla, že se soubor webu
    nepoužil: prohlížeč vezme systémové písmo stejného jména a návštěvník bez něj vidí náhradní.
    """
    rules = tmp / "conf.d"   # systémová pravidla (aliasy sans-serif, monospace …) bez těch, co přidávají fonty uživatele
    rules.mkdir()
    for rule in pathlib.Path("/etc/fonts/conf.d").glob("*.conf"):
        if "user" not in rule.name:
            (rules / rule.name).symlink_to(rule.resolve())
    conf = tmp / "fonts.conf"
    conf.write_text('<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig>'
                    f'<dir>/usr/share/fonts</dir><dir>/usr/local/share/fonts</dir><cachedir>{tmp}/cache</cachedir>'
                    f'<include ignore_missing="yes">{rules}</include></fontconfig>', encoding="utf-8")
    return {**os.environ, "FONTCONFIG_FILE": str(conf)}


def launch(pw, env: dict, **volby):
    """Chromium z Playwrightu, při nesouladu verzí systémový Chrome (oba s čistými fonty)."""
    from playwright.sync_api import Error as PlaywrightError
    try:
        return pw.chromium.launch(env=env, **volby)
    except PlaywrightError:   # prohlížeč z cache Playwrightu neodpovídá verzi balíčku
        return pw.chromium.launch(env=env, executable_path="/usr/bin/google-chrome", **volby)


def load(context, url: str, setup, block_fonts: bool, wait_for: str | None, prepare, origins=()):
    page = context.new_page()
    failed: list[str] = []
    if not block_fonts:
        page.on("request", lambda r: failed.append(bad) if (bad := foreign_font(r, url, origins)) else None)
        page.on("requestfailed", lambda r: failed.append(f"písmo se nenačetlo: {r.url}")
                if FONT_FILE.search(r.url) else None)
        page.on("response", lambda r: failed.append(f"písmo se nenačetlo: {r.status} {r.url}")
                if FONT_FILE.search(r.url) and r.status >= 400 else None)
    setup(page, block_fonts)
    page.goto(url)
    if not block_fonts:
        # font-display: optional nechá první návštěvu v náhradním písmu; měří se stav s načtenými písmy.
        page.evaluate("document.fonts.ready.then(() => true)")
        page.reload()
    if wait_for:
        page.wait_for_selector(wait_for)
    if prepare:
        prepare(page)
    page.wait_for_timeout(800)
    return page, failed


def matches(rendered: str, family: str) -> bool:
    """Vykreslené jméno ze souboru písma odpovídá rodině z CSS (např. „Archivo“ ~ „Archivo SemiBold“)."""
    return norm(rendered).startswith(norm(family)) or norm(family).startswith(norm(rendered))


def evaluate(label: str, a: dict, b: dict, failed: list[str], expect: set[str]) -> list[str]:
    """Porovná obě varianty a vrátí seznam selhání."""
    errors = [f"{label}: {problem}" for problem in dict.fromkeys(failed)]
    face_families = {f["family"].lower() for f in a["faces"]}
    loaded = {f["family"].lower() for f in a["faces"] if f["status"] == "loaded"}
    wrong: dict[str, set[str]] = {}
    fileless: dict[str, list[str]] = {}
    missing: dict[str, set[str]] = {}
    used = set()
    for el in a["elements"]:
        first = el["first"]
        if first in face_families or first in expect:
            same = [f for f in el["used"] if f["custom"] and matches(f["name"], first)]
            # Emoji kreslí systémové písmo emoji vždy, to není vada podmnožiny.
            others = [f for f in el["used"] if f not in same and "emoji" not in f["name"].lower()]
            names = ", ".join(sorted({f["name"] for f in others})) or "?"
            if not others and not same:
                continue
            if not same and not any(ch.isalpha() for ch in el["text"]):
                missing.setdefault(first, set()).add(f'{names} ({el["tag"]} "{el["text"]}")')
                continue
            if not same:
                local = any(matches(f["name"], first) for f in el["used"])
                note = " – systémové písmo stejného jména, ne soubor webu" if local else ""
                wrong.setdefault(first, set()).add(f'{names}{note} ({el["tag"]} "{el["text"]}")')
                continue
            used.add(first)
            if others:
                missing.setdefault(first, set()).add(f'{names} ({el["tag"]} "{el["text"]}")')
        elif any("emoji" not in f["name"].lower() for f in el["used"]):
            fileless.setdefault(first, []).append(f'{el["tag"]} "{el["text"]}"')
    for family, samples in wrong.items():
        errors.append(f"{label}: určené písmo „{family}“ se nevykreslilo, místo něj: {'; '.join(sorted(samples)[:3])}")
    for family, samples in missing.items():
        errors.append(f"{label}: písmu „{family}“ chybí znaky, část textu je v jiném písmu: {'; '.join(sorted(samples)[:3])}")
    for family, samples in fileless.items():
        errors.append(f"{label}: písmo „{family}“ nemá soubor na webu, prvků {len(samples)}: {'; '.join(samples[:3])}")
    for family in sorted(expect):
        if family not in loaded:
            errors.append(f"{label}: určené písmo „{family}“ se nenačetlo (document.fonts)")
        elif family not in used:
            errors.append(f"{label}: určené písmo „{family}“ se načetlo, ale nic jím není vykreslené")
    if b["hscroll"] > max(a["hscroll"], 0):
        errors.append(f"{label}: s náhradním písmem vzniká vodorovný posuv {b['hscroll']} px")
    new_clips = sorted(set(b["clipped"]) - set(a["clipped"]))
    if new_clips:
        errors.append(f"{label}: s náhradním písmem je oříznutý text: {'; '.join(new_clips[:5])}")
    return errors


def run(urls, expect, widths=(360, 1440), schemes=("light", "dark"), out=None,
        context_kwargs=None, setup=default_setup, wait_for=None, prepare=None, origins=()) -> list[str]:
    """Spustí kontrolu; vrátí seznam selhání (prázdný = PASS). prepare(page) může např. přepnout motiv."""
    from playwright.sync_api import sync_playwright
    expect_set = {e.strip().lower() for e in expect if e.strip()}
    own = tuple(o.strip().rstrip("/").lower() for o in origins if o.strip())
    out_dir = pathlib.Path(out) if out else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
    errors: list[str] = []
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        br = launch(pw, clean_font_env(pathlib.Path(tmp)))
        for url in urls:
            for width in widths:
                for scheme in schemes:
                    label = f"{url} {width}px {scheme}"
                    shots = {}
                    for block in (False, True):
                        ctx = br.new_context(viewport={"width": width, "height": 900}, color_scheme=scheme, reduced_motion="reduce",
                                             **(context_kwargs or {}))
                        page, failed = load(ctx, url, setup, block, wait_for, prepare and (lambda p, s=scheme: prepare(p, s)), own)
                        shots[block] = (measure(page), failed)
                        if out_dir:
                            slug = re.sub(r"[^A-Za-z0-9]+", "_", url.split("://", 1)[-1]).strip("_")[-60:]
                            name = f"{slug}_{width}_{scheme}_{'nahradni' if block else 'pisma'}.png"
                            page.screenshot(path=str(out_dir / name), full_page=True)
                        ctx.close()
                    found = evaluate(label, shots[False][0], shots[True][0], shots[False][1], expect_set)
                    print(("FAIL " if found else "OK   ") + label)
                    errors += found
        br.close()
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("urls", nargs="+")
    parser.add_argument("--expect", required=True, help="určená písma, oddělená čárkou")
    parser.add_argument("--widths", default="360,1440")
    parser.add_argument("--schemes", default="light,dark")
    parser.add_argument("--out")
    parser.add_argument("--wait")
    parser.add_argument("--allow-origin", default="", help="vlastní CDN z faktů projektu, např. https://cdn.example.cz")
    parser.add_argument("--storage-state", help="přihlášená relace (Playwright storageState JSON)")
    args = parser.parse_args()
    if not args.expect.replace(",", "").strip():
        parser.error("--expect je prázdné: každý web musí mít vlastní písmo (architektura-a-vykon.md, Fonty)")
    errors = run(args.urls, args.expect.split(","),
                 [int(w) for w in args.widths.split(",")], args.schemes.split(","), args.out, wait_for=args.wait,
                 origins=args.allow_origin.split(","),
                 context_kwargs={"storage_state": args.storage_state} if args.storage_state else None)
    for error in errors:
        print("  " + error)
    print(f"{len(errors)} chyb")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
