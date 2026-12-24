"""Chromium pro test se čtečkou: volby kontextu, jazyky stránek a průchod."""

from __future__ import annotations

import json
import pathlib
from typing import Any

from ctecka.pruchod import projit
from ctecka.rec import LogOrcy


def kontext_volby(
    sirka: int,
    vyska: int,
    storage_state: str | None = None,
    headers_file: str | None = None,
) -> dict[str, Any]:
    """Volby pro Playwright new_context včetně volitelného přihlášení."""
    volby: dict[str, Any] = {"viewport": {"width": sirka, "height": vyska}}
    if storage_state:
        volby["storage_state"] = storage_state
    if headers_file:
        volby["extra_http_headers"] = json.loads(
            pathlib.Path(headers_file).read_text(encoding="utf-8")
        )
    return volby


def _spustit(p: Any, env: dict[str, str]) -> Any:
    return p.chromium.launch(
        headless=False,
        args=["--ozone-platform=wayland", "--force-renderer-accessibility"],
        env=env,
    )


def jazyky_stranek(base: str, stranky: list[dict[str, Any]], volby: dict[str, Any], env: dict[str, str]) -> list[str]:
    """`lang` každé stránky scénáře. Bez skriptů stránky: podstrčené odpovědi
    ještě neplatí a skript by mohl něco odeslat na server."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        prohlizec = _spustit(p, env)
        try:
            page = prohlizec.new_context(**volby, java_script_enabled=False).new_page()
            jazyky = []
            for stranka in stranky:
                page.goto(base + stranka["adresa"])
                jazyky.append((page.locator("html").get_attribute("lang") or "").strip())
            return jazyky
        finally:
            prohlizec.close()


def pruchod(base: str, stranky: list[dict[str, Any]], log: LogOrcy, volby: dict[str, Any], env: dict[str, str]) -> list[dict[str, Any]]:
    """Projde stránky v prohlížeči s jazykem `env`; vrací výsledek kroků."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        prohlizec = _spustit(p, env)
        page = prohlizec.new_context(**volby).new_page()
        cdp = page.context.new_cdp_session(page)
        cdp.send("Accessibility.enable")
        try:
            return projit(page, cdp, log, base, stranky)
        finally:
            prohlizec.close()
