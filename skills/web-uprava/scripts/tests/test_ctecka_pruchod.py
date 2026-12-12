"""Testy akcí a očekávaných textů scénáře čtečky (bez prohlížeče)."""

from __future__ import annotations

import pathlib
import sys
import unittest
from typing import Any

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from ctecka.pruchod import _akce, _ocekavane, _podstrcit


class _Lokator:
    def __init__(self, stranka: _Stranka, sel: str) -> None:
        self.stranka, self.sel = stranka, sel

    @property
    def first(self) -> _Lokator:
        return self

    def evaluate(self, _js: str) -> str:
        return self.stranka.texty.get(self.sel, "")

    def focus(self) -> None:
        self.stranka.akce.append(("fokus", self.sel))

    def click(self) -> None:
        self.stranka.akce.append(("klik", self.sel))


class _Klavesnice:
    def __init__(self, stranka: _Stranka) -> None:
        self.stranka = stranka

    def press(self, k: str) -> None:
        self.stranka.akce.append(("klavesa", k))

    def type(self, t: str) -> None:
        self.stranka.akce.append(("psat", t))


class _Stranka:
    def __init__(self, texty: dict[str, str] | None = None, aktivni: str = "") -> None:
        self.texty = texty or {}
        self.aktivni = aktivni
        self.akce: list[tuple[str, str]] = []
        self.trasy: dict[str, Any] = {}
        self.keyboard = _Klavesnice(self)

    def locator(self, sel: str) -> _Lokator:
        return _Lokator(self, sel)

    def evaluate(self, _js: str) -> str:
        return self.aktivni

    def route(self, adresa: str, obsluha: Any) -> None:
        self.trasy[adresa] = obsluha


class _Cdp:
    def __init__(self, role: str, jmeno: str) -> None:
        self.role, self.jmeno = role, jmeno

    def send(self, metoda: str, _p: dict[str, Any]) -> dict[str, Any]:
        if metoda == "Runtime.evaluate":
            return {"result": {"objectId": "1"}}
        return {"nodes": [{"role": {"value": self.role}, "name": {"value": self.jmeno}}]}


class Akce(unittest.TestCase):
    def test_psat_vlozi_text(self) -> None:
        s = _Stranka()
        _akce(s, {"psat": "Jan Novák"})
        self.assertEqual(s.akce, [("psat", "Jan Novák")])

    def test_krok_bez_akce_je_chyba(self) -> None:
        with self.assertRaises(ValueError):
            _akce(_Stranka(), {"ocekavej": "nic"})


class Ocekavane(unittest.TestCase):
    def test_nic_nic_nekontroluje(self) -> None:
        self.assertEqual(_ocekavane(_Stranka(), _Cdp("", ""), {"ocekavej": "nic"}), ([], []))

    def test_rec_je_doslovny_text(self) -> None:
        texty, chyby = _ocekavane(_Stranka(), _Cdp("", ""), {"ocekavej": {"rec": "rozbaleno"}})
        self.assertEqual((texty, chyby), (["rozbaleno"], []))

    def test_seznam_fokus_a_hlaseni(self) -> None:
        s = _Stranka({"#err": "Vyplňte zprávu."}, aktivni="")
        texty, chyby = _ocekavane(s, _Cdp("textbox", "Zpráva"), {"ocekavej": ["fokus", "#err"]})
        self.assertEqual(texty, ["Zpráva", "Vyplňte zprávu."])
        self.assertEqual(chyby, [])

    def test_prazdne_hlaseni_je_chyba(self) -> None:
        _, chyby = _ocekavane(_Stranka(), _Cdp("", ""), {"ocekavej": "#err"})
        self.assertEqual(len(chyby), 1)

    def test_viditelny_text_mimo_jmeno(self) -> None:
        s = _Stranka(aktivni="Odeslat")
        _, chyby = _ocekavane(s, _Cdp("button", "Poslat poptávku"), {})
        self.assertIn("SC 2.5.3", chyby[0])


class Odpovedi(unittest.TestCase):
    def test_kazda_adresa_ma_vlastni_odpoved(self) -> None:
        s = _Stranka()
        _podstrcit(s, [{"adresa": "**/a", "json": {"x": 1}}, {"adresa": "**/b", "status": 500}])
        vyrizeno: dict[str, tuple[int, str]] = {}

        class _Route:
            def __init__(self, a: str) -> None:
                self.a = a

            def fulfill(self, status: int, content_type: str, body: str) -> None:
                vyrizeno[self.a] = (status, body)

        for adresa, obsluha in s.trasy.items():
            obsluha(_Route(adresa), object())
        self.assertEqual(vyrizeno, {"**/a": (200, '{"x": 1}'), "**/b": (500, "{}")})


if __name__ == "__main__":
    unittest.main()
