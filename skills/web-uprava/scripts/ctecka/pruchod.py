"""Průchod webem podle scénáře projektu v Chromiu (headed, Wayland) pod Orcou.

Každý krok provede akci (`klavesa`, `fokus`, `klik`, `psat`), počká, až
Orca domluví, a porovná její řeč s textem stránky. `ocekavej` je jedna
položka nebo seznam:

- `"fokus"` (výchozí): přístupné jméno prvku s fokusem, jak ho spočítal
  prohlížeč (CDP Accessibility). Viditelný text ovládacího prvku musí být
  ve jméně (SC 2.5.3) a Orca musí jméno vyslovit celé.
- `"<selektor>"`: text prvku (živá oblast, hlášení, chyba pole); Orca ho
  musí vyslovit celý (SC 4.1.3).
- `{"rec": "<text>"}`: doslovná řeč Orcy v jazyce stránky, typicky změna
  stavu po aktivaci prvku s fokusem (`"rozbaleno"`, SC 4.1.2); Orca po ní
  jméno znovu neříká.
- `"nic"`: jen přechod (Tab na další prvek), nic se nekontroluje.

Text prvku musí navíc zaznít hlasem v jeho jazyce (nejbližší `lang`).
`"viditelny": "<selektor>"` navíc: viditelný text toho prvku (titulek
dialogu) musí být v přístupném jméně i v řeči. `"cekej": "<selektor>"`
počká, až se prvek zobrazí (výsledek odeslání formuláře). Stránka může mít
`odpovedi`: podstrčené odpovědi API (`adresa` jako glob, `json`, `status`),
aby průchod formulářem nic skutečně neodeslal.
"""

from __future__ import annotations

import json
from typing import Any

from ctecka.rec import LogOrcy, chyba_hlasu, norm, obsahuje

OVLADACI = {"button", "link", "menuitem", "tab", "checkbox", "radio", "switch", "option"}
_TEXT_JS = "el => (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim()"
_JAZYK_JS = "el => el.closest('[lang]')?.lang || ''"


def _jmeno_fokusu(cdp: Any) -> tuple[str, str]:
    """Role a přístupné jméno prvku s fokusem podle prohlížeče."""
    obj = cdp.send("Runtime.evaluate", {"expression": "document.activeElement"})["result"]
    if "objectId" not in obj:
        return "", ""
    uzly = cdp.send(
        "Accessibility.getPartialAXTree", {"objectId": obj["objectId"], "fetchRelatives": False}
    )
    uzel = uzly["nodes"][0] if uzly.get("nodes") else {}
    return uzel.get("role", {}).get("value", ""), uzel.get("name", {}).get("value", "")


def _akce(page: Any, krok: dict[str, Any]) -> None:
    if "klavesa" in krok:
        page.keyboard.press(krok["klavesa"])
    elif "fokus" in krok:
        page.locator(krok["fokus"]).first.focus()
    elif "klik" in krok:
        page.locator(krok["klik"]).first.click()
    elif "psat" in krok:
        page.keyboard.type(krok["psat"])
    else:
        raise ValueError(f"krok bez akce (klavesa, fokus, klik, psat): {krok}")


def _fokus(page: Any, cdp: Any, krok: dict[str, Any], texty: list[str], chyby: list[str]) -> None:
    role, jmeno = _jmeno_fokusu(cdp)
    if not jmeno:
        chyby.append(f"prvek s fokusem ({role or 'žádný'}) nemá přístupné jméno")
    else:
        texty.append(jmeno)
    viditelny = page.evaluate(f"({_TEXT_JS})(document.activeElement)")
    if role in OVLADACI and viditelny and norm(viditelny) not in norm(jmeno):
        chyby.append(f"viditelný text {viditelny!r} není v přístupném jméně {jmeno!r} (SC 2.5.3)")
    if "viditelny" in krok:
        nadpis = page.locator(krok["viditelny"]).first.evaluate(_TEXT_JS)
        if not nadpis or norm(nadpis) not in norm(jmeno):
            chyby.append(f"viditelný text {nadpis!r} ({krok['viditelny']}) není ve jméně {jmeno!r}")
        elif nadpis not in texty:
            texty.append(nadpis)


def _ocekavane(page: Any, cdp: Any, krok: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Texty, které musí zaznít, a chyby zjištěné už na stránce."""
    texty: list[str] = []
    chyby: list[str] = []
    cile = krok.get("ocekavej", "fokus")
    for cil in cile if isinstance(cile, list) else [cile]:
        if cil == "nic":
            continue
        if isinstance(cil, dict):
            texty.append(str(cil["rec"]))
            continue
        if cil == "fokus":
            _fokus(page, cdp, krok, texty, chyby)
            continue
        text = page.locator(cil).first.evaluate(_TEXT_JS)
        if not text:
            chyby.append(f"hlášení {cil} je prázdné")
        else:
            texty.append(text)
    return texty, chyby


def _jazyky(page: Any, krok: dict[str, Any]) -> set[str]:
    """Jazyky (`lang`) prvků, jejichž text má v kroku zaznít; bez doslovné řeči Orcy."""
    cile = krok.get("ocekavej", "fokus")
    jazyky = set()
    for cil in cile if isinstance(cile, list) else [cile]:
        if cil == "fokus":
            jazyky.add(page.evaluate(f"({_JAZYK_JS})(document.activeElement)"))
        elif isinstance(cil, str) and cil != "nic":
            jazyky.add(page.locator(cil).first.evaluate(_JAZYK_JS))
    return jazyky


def _podstrcit(page: Any, odpovedi: list[dict[str, Any]]) -> None:
    """Odpovědi API ze scénáře; požadavek na server nikdy neodejde."""
    for odp in odpovedi:
        telo = json.dumps(odp.get("json", {}))
        stav = int(odp.get("status", 200))
        page.route(
            odp["adresa"],
            lambda route, _req=None, t=telo, s=stav: route.fulfill(
                status=s, content_type="application/json", body=t
            ),
        )


def _pockej(page: Any, krok: dict[str, Any]) -> list[str]:
    """Výsledek akce, který přijde později (odpověď API): počká na prvek."""
    if "cekej" not in krok:
        return []
    # Až tady: unit testy modulu běží i bez Playwrightu.
    from playwright.sync_api import TimeoutError as VyprselCas

    try:
        page.locator(krok["cekej"]).first.wait_for(state="visible", timeout=10_000)
    except VyprselCas:
        return [f"{krok['cekej']} se do 10 s nezobrazil"]
    return []


def projit(
    page: Any, cdp: Any, log: LogOrcy, base: str, stranky: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Projde stránky scénáře (všechny v jednom jazyce); vrací výsledek každého kroku."""
    vysledky: list[dict[str, Any]] = []
    for stranka in stranky:
        page.unroute_all()
        _podstrcit(page, stranka.get("odpovedi", []))
        page.goto(base + stranka["adresa"])
        if "cekej" in stranka:
            page.locator(stranka["cekej"]).first.wait_for()
        page.bring_to_front()
        log.pockej_na_ticho(log.delka(), nejdele_s=4.0)
        for krok in stranka["kroky"]:
            od = log.delka()
            _akce(page, krok)
            chyby_cekani = _pockej(page, krok)
            rec = log.pockej_na_ticho(od)
            texty, chyby = _ocekavane(page, cdp, krok)
            if any(not obsahuje(t, rec) for t in texty):
                rec = log.pockej_na_texty(od, texty)
            chyby = chyby_cekani + chyby
            chyby += [f"Orca nevyslovila {t!r}" for t in texty if not obsahuje(t, rec)]
            jazyky = _jazyky(page, krok)
            if jazyky and not chyby:
                hlasy = log.hlasy(od)
                chyby += [c for t in texty if (c := chyba_hlasu(t, jazyky, hlasy))]
            vysledky.append(
                {
                    "popis": f"{stranka['adresa']}: {krok.get('popis', '')}",
                    "ocekavano": texty,
                    "rec": rec,
                    "chyby": chyby,
                }
            )
    return vysledky
