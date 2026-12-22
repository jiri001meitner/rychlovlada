"""Orca z main pro test se čtečkou: aktualizace, stav a pojistka (ctecka/orca_main, behy)."""

from __future__ import annotations

import contextlib
import datetime
import io
import os
import pathlib
import sys
import tempfile
import unittest
from typing import Any
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from ctecka import behy, orca_main
from ctecka.orca_main import Orca

NOVA = Orca("b" * 40, pathlib.Path("/cache/b/bin/orca"), pathlib.Path("/cache/b"))
DOBRA = Orca("a" * 40, pathlib.Path("/cache/a/bin/orca"), pathlib.Path("/cache/a"))
PROSEL = [{"popis": "/: tlačítko", "ocekavano": ["Další"], "rec": ["Další"], "chyby": []}]
SELHAL = [{"popis": "/: pole", "ocekavano": ["E-mail"], "rec": [], "chyby": ["Orca nevyslovila"]}]


class Aktualizace(unittest.TestCase):
    dnes = datetime.date(2026, 12, 21)

    def test_bez_zaznamu_stahnout(self) -> None:
        self.assertTrue(orca_main.je_cas_aktualizovat({}, self.dnes))

    def test_do_tydne_ne(self) -> None:
        stav = {"kontrola": "2026-12-15", "nejnovejsi": "a" * 40}
        self.assertFalse(orca_main.je_cas_aktualizovat(stav, self.dnes))

    def test_po_tydnu_ano(self) -> None:
        stav = {"kontrola": "2026-12-14", "nejnovejsi": "a" * 40}
        self.assertTrue(orca_main.je_cas_aktualizovat(stav, self.dnes))

    def test_chybny_datum_stahnout(self) -> None:
        self.assertTrue(orca_main.je_cas_aktualizovat({"kontrola": "x", "nejnovejsi": "a"}, self.dnes))


class Stav(unittest.TestCase):
    def test_zapis_a_cteni(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cache = pathlib.Path(tmp) / "orca"
            orca_main.ulozit_stav(cache, {"dobry": "a" * 40})
            self.assertEqual(orca_main.nacist_stav(cache), {"dobry": "a" * 40})

    def test_poskozeny_soubor_je_prazdny_stav(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pathlib.Path(tmp, "stav.json").write_text("{nedokončeno", encoding="utf-8")
            self.assertEqual(orca_main.nacist_stav(pathlib.Path(tmp)), {})

    def test_zapsat_dobrou_jen_z_main(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"XDG_CACHE_HOME": tmp}):
            orca_main.zapsat_dobrou(orca_main.systemova())
            self.assertEqual(orca_main.nacist_stav(orca_main._cache()), {})
            orca_main.zapsat_dobrou(NOVA)
            self.assertEqual(orca_main.nacist_stav(orca_main._cache())["dobry"], NOVA.commit)

    def test_uklid_necha_jen_pouzivane(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cache = pathlib.Path(tmp)
            for nazev in ("a" * 40, "b" * 40, "c" * 40, "git"):
                (cache / nazev).mkdir()
            orca_main._uklidit(cache, {"a" * 40, "b" * 40})
            self.assertEqual(sorted(p.name for p in cache.iterdir()), ["a" * 40, "b" * 40, "git"])


class Prostredi(unittest.TestCase):
    def test_systemova_bez_promennych(self) -> None:
        self.assertEqual(orca_main.systemova().prostredi(), {})

    def test_schemata_z_cache(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            schemata = pathlib.Path(tmp, "share", "glib-2.0", "schemas")
            schemata.mkdir(parents=True)
            orca = Orca("a" * 40, pathlib.Path(tmp, "bin", "orca"), pathlib.Path(tmp))
            self.assertEqual(orca.prostredi(), {"GSETTINGS_SCHEMA_DIR": str(schemata)})


class Pojistka(unittest.TestCase):
    def _spustit(self, vysledky: dict[str | None, list[dict[str, Any]]], zaloha: Orca | None) -> tuple[int, list[str | None], str, list[Orca]]:
        spustene: list[str | None] = []
        dobre: list[Orca] = []

        def beh(orca: Orca) -> list[dict[str, Any]]:
            spustene.append(orca.commit)
            return vysledky[orca.commit]

        vystup = io.StringIO()
        with mock.patch.object(behy, "vybrat", return_value=(NOVA, zaloha)), \
                mock.patch.object(orca_main, "zapsat_dobrou", side_effect=dobre.append), \
                contextlib.redirect_stdout(vystup):
            kod = behy.s_pojistkou(beh, "main")
        return kod, spustene, vystup.getvalue(), dobre

    def test_projde_a_zapamatuje(self) -> None:
        kod, spustene, _, dobre = self._spustit({NOVA.commit: PROSEL}, DOBRA)
        self.assertEqual((kod, spustene, dobre), (0, [NOVA.commit], [NOVA]))

    def test_chyba_nove_orcy(self) -> None:
        kod, spustene, vystup, dobre = self._spustit({NOVA.commit: SELHAL, DOBRA.commit: PROSEL}, DOBRA)
        self.assertEqual((kod, spustene, dobre), (0, [NOVA.commit, DOBRA.commit], []))
        self.assertIn("chybu přinesla Orca main", vystup)

    def test_chyba_webu(self) -> None:
        kod, spustene, vystup, _ = self._spustit({NOVA.commit: SELHAL, DOBRA.commit: SELHAL}, DOBRA)
        self.assertEqual((kod, spustene), (1, [NOVA.commit, DOBRA.commit]))
        self.assertNotIn("chybu přinesla", vystup)

    def test_bez_zalohy_selze(self) -> None:
        kod, spustene, _, _ = self._spustit({NOVA.commit: SELHAL}, None)
        self.assertEqual((kod, spustene), (1, [NOVA.commit]))

    def test_nejde_sestavit_bezi_systemova(self) -> None:
        vystup = io.StringIO()
        chyba = orca_main.NejdeSestavit("chybí meson")
        with mock.patch.object(orca_main, "pripravit", side_effect=chyba), contextlib.redirect_stdout(vystup):
            orca, zaloha = behy.vybrat("main")
        self.assertEqual((orca, zaloha), (orca_main.systemova(), None))
        self.assertIn("chybí meson", vystup.getvalue())


class Kod(unittest.TestCase):
    def test_ticho_celou_dobu_je_chyba(self) -> None:
        self.assertEqual(behy.kod([{"popis": "x", "ocekavano": [], "rec": [], "chyby": []}]), 1)

    def test_prazdny_scenar_je_chyba(self) -> None:
        self.assertEqual(behy.kod([]), 1)


if __name__ == "__main__":
    unittest.main()
