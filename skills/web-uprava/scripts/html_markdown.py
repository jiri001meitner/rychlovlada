"""Převod obsahu prvku main ze sestaveného HTML na Markdown pro llms-full.txt.

Formát určuje standard ai-citelnost.md (oddíl llms.txt a llms-full.txt):
nadpisy posunuté o úroveň níž, odstavce, seznamy, tabulky, citace a odkazy
s absolutní URL; navigace, formuláře, skripty, obrázky a skrytý obsah se
vynechávají. Jen standardní knihovna.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from urllib.parse import urljoin

from html_prvky import BLOKY, MEZERY, PRAZDNE, TEXTOVE, VYNECHAT, druh


class HtmlNaMarkdown(HTMLParser):
    """Sbírá bloky Markdownu z prvku main (bez main z celého body)."""

    def __init__(self, zakladni_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.zakladni_url = zakladni_url
        self.bloky: list[str] = []
        self.radek: list[str] = []
        self.predpona = ""
        self.h1 = ""
        self.titulek = ""
        self.v_title = False
        self.hloubka_main = 0
        self.ma_main = False
        self.preskocit = 0                    # hloubka vynechaného podstromu
        self.seznamy: list[list[int]] = []    # [další číslo, 0 = odrážky]
        self.odkazy: list[tuple[str | None, int, int]] = []   # (URL, začátek v řádku, řádek)
        self.radku = 0                        # počet vyprázdnění řádku
        self.bunky: list[str] | None = None
        self.citace = 0
        self.po_konci = False                 # konec prvku bez textu za ním

    def _text(self) -> str:
        return MEZERY.sub(" ", "".join(self.radek)).strip()

    def _uzavri(self) -> None:
        text = self._text()
        self.radek = []
        self.radku += 1
        if self.bunky is not None:
            if text:
                self.bunky.append(text.replace("|", "\\|"))
            return
        if text:
            self.bloky.append(f"{'> ' * self.citace}{self.predpona}{text}")
        self.predpona = ""

    def _sbirat(self) -> bool:
        return self.preskocit == 0 and (self.hloubka_main > 0 or not self.ma_main)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "title":
            self.v_title = True
        if self.preskocit:
            if tag not in PRAZDNE:
                self.preskocit += 1
            return
        if tag == "main":
            if not self.ma_main:
                self.bloky, self.radek, self.predpona = [], [], ""
            self.ma_main = True
            self.hloubka_main += 1
        skryte = "hidden" in a or a.get("aria-hidden") == "true"
        if (tag in VYNECHAT or skryte) and tag not in PRAZDNE:
            self.preskocit = 1
            return
        if self._sbirat():
            if self.po_konci and tag not in TEXTOVE:
                self.radek.append(" ")
            self.po_konci = False
            self._otevri(tag, a)

    def _otevri(self, tag: str, a: dict[str, str | None]) -> None:
        if tag == "h1":
            self._uzavri()
        elif re.fullmatch(r"h[2-6]", tag):
            self._uzavri()
            self.predpona = "#" * min(int(tag[1]) + 1, 6) + " "
        elif tag in ("ul", "ol"):
            self._uzavri()
            self.seznamy.append([1 if tag == "ol" else 0])
        elif tag == "li":
            self._uzavri()
            odsazeni = "  " * max(len(self.seznamy) - 1, 0)
            cislo = self.seznamy[-1][0] if self.seznamy else 0
            self.predpona = f"{odsazeni}{cislo}. " if cislo else f"{odsazeni}- "
            if cislo:
                self.seznamy[-1][0] += 1
        elif tag == "tr":
            self._uzavri()
            self.bunky = []
        elif tag in ("td", "th") and self.bunky is not None:
            self.radek = []
            self.radku += 1
        elif tag == "blockquote":
            self._uzavri()
            self.citace += 1
        elif tag == "a":
            href = (a.get("href") or "").strip()
            platny = bool(href) and not href.startswith(("#", "javascript:"))
            url = urljoin(self.zakladni_url, href) if platny else None
            self.odkazy.append((url, len(self.radek), self.radku))
        elif tag == "br":
            self.radek.append(" ")
        elif tag in BLOKY:
            self._uzavri()

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.v_title = False
        self.po_konci = tag not in TEXTOVE
        if self.preskocit:
            if tag not in PRAZDNE:
                self.preskocit -= 1
            return
        if self._sbirat():
            self._zavri(tag)
        if tag == "main":
            self.hloubka_main = max(self.hloubka_main - 1, 0)

    def _zavri(self, tag: str) -> None:
        if tag == "h1":
            self.h1 = self.h1 or self._text()
            self.radek = []
            self.radku += 1
        elif tag == "a" and self.odkazy:
            url, zacatek, radek = self.odkazy.pop()
            if url and radek != self.radku:     # odkaz kolem bloků (karta článku)
                self._uzavri()
                self.bloky.append(f"<{url}>")
            elif url and "".join(self.radek[zacatek:]).strip():   # bez textu = jen obrázek
                self.radek.insert(zacatek, " [")
                self.radek.append(f"]({url})")
        elif tag in ("td", "th") and self.bunky is not None:
            self._uzavri()
        elif tag == "tr" and self.bunky is not None:
            bunky, self.bunky = self.bunky, None
            if bunky:
                if not (self.bloky and self.bloky[-1].startswith("| ")):
                    self.bloky.append("| " + " | ".join(bunky) + " |")
                    bunky = ["---"] * len(bunky)     # oddělovač hlavičky (GFM)
                self.bloky.append("| " + " | ".join(bunky) + " |")
        elif tag in ("ul", "ol"):
            self._uzavri()
            if self.seznamy:
                self.seznamy.pop()
        elif tag == "blockquote":
            self._uzavri()
            self.citace = max(self.citace - 1, 0)
        elif tag in BLOKY or tag == "li" or re.fullmatch(r"h[2-6]", tag):
            self._uzavri()

    def handle_data(self, data: str) -> None:
        if self.v_title:
            self.titulek += data
        if self._sbirat():
            self.radek.append(data)
            self.po_konci = self.po_konci and not data.strip()

    def markdown(self) -> str:
        """Bloky oddělené prázdným řádkem; položky seznamů a řádky tabulek k sobě."""
        self._uzavri()
        vystup: list[str] = []
        for blok in self.bloky:
            if vystup and not druh(blok) == druh(vystup[-1]) != "":
                vystup.append("")
            vystup.append(blok)
        return "\n".join(vystup)


def preved(html: str, zakladni_url: str) -> tuple[str, str]:
    """Vrátí (nadpis H1 stránky, jinak <title>; obsah main jako Markdown)."""
    parser = HtmlNaMarkdown(zakladni_url)
    parser.feed(html)
    parser.close()
    obsah = parser.markdown()
    return MEZERY.sub(" ", parser.h1 or parser.titulek).strip(), obsah
