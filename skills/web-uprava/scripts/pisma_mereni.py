"""Měření písem ve stránce (Chromium, Playwright): co se načetlo a čím se text skutečně vykreslil.

Vypočtený `font-family` neříká, jestli se písmo opravdu použilo: když se soubor
nenačte nebo rodina neexistuje, prohlížeč tiše vykreslí náhradní. Proto se
vykreslené písmo čte přes CDP `CSS.getPlatformFontsForNode`.
"""
from __future__ import annotations

import re
from urllib.parse import urlsplit

from playwright.sync_api import Error as PlaywrightError

GENERIC = {"serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui", "ui-serif",
           "ui-sans-serif", "ui-monospace", "ui-rounded", "emoji", "math", "fangsong",
           "-apple-system", "blinkmacsystemfont", "inherit", "initial"}
FONT_FILE = re.compile(r"\.(woff2?|ttf|otf|eot)(\?|#|$)", re.IGNORECASE)
# Služby, ze kterých se písma typicky vkládají cizím stylem (@import, <link>); i jejich CSS je vada.
FONT_HOSTS = re.compile(r"(^|\.)(fonts\.googleapis\.com|fonts\.gstatic\.com|use\.typekit\.net|p\.typekit\.net"
                        r"|fonts\.bunny\.net|fast\.fonts\.net|use\.fontawesome\.com|kit\.fontawesome\.com)$", re.IGNORECASE)
LIMIT = 600   # nejvýš tolik textových prvků na stránku (stačí na pokrytí, drží rychlost)

# Viditelné prvky s vlastním textem; každý dostane data-fk-i pro dotaz přes CDP.
MARK_JS = """(limit) => {
  const out = [];
  for (const el of document.body.querySelectorAll('*')) {
    if (out.length >= limit) break;
    if (['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE', 'SVG'].includes(el.tagName)) continue;
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.data.trim());
    if (!own) continue;
    const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    if (!r.width || !r.height || s.visibility === 'hidden' || s.display === 'none') continue;
    el.setAttribute('data-fk-i', String(out.length));
    out.push({ family: s.fontFamily, tag: el.tagName.toLowerCase(),
               text: [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.data).join(' ').trim().slice(0, 40) });
  }
  return out;
}"""

FACES_JS = """async () => { await document.fonts.ready;
  return [...document.fonts].map(f => ({ family: f.family.replace(/^["']|["']$/g, ''), status: f.status,
                                         weight: f.weight, style: f.style })); }"""

# Prvky, jejichž text je oříznutý (overflow hidden/clip nebo ellipsis) – index podle data-fk-i nebo selektoru.
CLIP_JS = """() => [...document.querySelectorAll('[data-fk-i]')].filter(el => {
  const s = getComputedStyle(el);
  const clips = /hidden|clip/.test(s.overflowX + s.overflowY) || s.textOverflow === 'ellipsis';
  return clips && (el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 1);
}).map(el => (el.getAttribute('data-fk-i') + ' ' + el.tagName.toLowerCase() + ' "' + el.textContent.trim().slice(0, 30) + '"'))"""

HSCROLL_JS = "() => document.documentElement.scrollWidth - document.documentElement.clientWidth"


def origin(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}".lower()


def foreign_font(request, page_url: str, allowed: tuple[str, ...] = ()) -> str | None:
    """Popis vady, když písmo (nebo styl služby s písmy) nejde z původu stránky; jinak None.

    Písmo musí jít servírovat z našeho webu: sítě bez prostupu na cizí služby by ho jinak nedostaly.
    """
    url = urlsplit(request.url)
    if url.scheme in {"data", "blob"}:
        return None
    is_font = request.resource_type == "font" or bool(FONT_FILE.search(request.url))
    if FONT_HOSTS.search(url.hostname or ""):
        return f"písmo ze služby třetí strany: {request.url}"
    if is_font and origin(request.url) not in {origin(page_url), *allowed}:
        return f"písmo z cizího původu: {request.url}"
    return None


def first_family(stack: str) -> str:
    """První rodina z vypočteného font-family, bez uvozovek, malými písmeny."""
    return stack.split(",", maxsplit=1)[0].strip().strip("\"'").lower()


def norm(name: str) -> str:
    return re.sub(r"[\s_-]+", "", name).lower()


def rendered_fonts(page, count: int) -> list[list[dict]]:
    """Pro každý označený prvek písma, kterými se vykreslily jeho VLASTNÍ textové uzly.

    CSS.getPlatformFontsForNode na prvku započítá i potomky (např. „AI“ v jiném písmu uvnitř
    „mordecAI“), proto se ptáme na jednotlivé textové uzly a jejich výsledky sčítáme.
    """
    cdp = page.context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    root = cdp.send("DOM.getDocument", {"depth": -1})["root"]
    result: list[dict[str, dict]] = [{} for _ in range(count)]
    stack = [root]
    while stack:
        node = stack.pop()
        children = node.get("children", [])
        stack.extend(children)
        attrs = node.get("attributes", [])
        if "data-fk-i" not in attrs[::2]:
            continue
        index = int(attrs[attrs.index("data-fk-i") + 1])
        for child in children:
            if child["nodeType"] != 3 or not child.get("nodeValue", "").strip():
                continue
            try:
                fonts = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": child["nodeId"]})["fonts"]
            except PlaywrightError as chyba:
                if "Could not find node" not in str(chyba):
                    raise
                continue    # skript stránky uzel mezitím nahradil (animace), nevykresluje se
            for font in fonts:
                seen = result[index].setdefault(font["familyName"], dict(font, glyphCount=0))
                seen["glyphCount"] += font["glyphCount"]
    cdp.detach()
    return [list(fonts.values()) for fonts in result]


def measure(page) -> dict:
    """Stav písem ve stránce: rodiny z @font-face, prvky s určeným a vykresleným písmem."""
    faces = page.evaluate(FACES_JS)
    elements = page.evaluate(MARK_JS, LIMIT)
    fonts = rendered_fonts(page, len(elements))
    for element, used in zip(elements, fonts, strict=True):
        element["first"] = first_family(element["family"])
        element["used"] = [{"name": f["familyName"], "custom": bool(f.get("isCustomFont")),
                            "glyphs": f["glyphCount"]} for f in used]
    return {"faces": faces, "elements": elements, "clipped": page.evaluate(CLIP_JS),
            "hscroll": page.evaluate(HSCROLL_JS)}
