"""Kontrola polí s heslem (kontrola_hesel.py): type=password jen pro heslo účtu."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from kontrola_hesel import nalezy

PRIHLASENI = ('<form><input id="username" name="username" autocomplete="username">'
              '<input id="password" type="password" autocomplete="current-password"></form>')


class HeslaTest(unittest.TestCase):
    """Přihlášení a změna hesla projdou, ostatní pole s heslem ne."""

    def test_prihlaseni_a_zmena_hesla(self) -> None:
        self.assertEqual(nalezy(PRIHLASENI), [])
        zmena = ('<form><input type="email" name="e"><input type="password" autocomplete="new-password">'
                 '<input type="password" autocomplete="new-password"></form>')
        self.assertEqual(nalezy(zmena), [])

    def test_tajemstvi_jako_heslo(self) -> None:
        for html in ('<input type="password" id="keyPrivate" autocomplete="off">',
                     '<form><input type="PASSWORD" id="token" autocomplete="new-password"></form>',
                     '<form><input name="zone"><input type="password" autocomplete="current-password"></form>'):
            with self.subTest(html=html):
                self.assertEqual(len(nalezy(html)), 1)

    def test_maskovane_textove_pole(self) -> None:
        self.assertEqual(nalezy('<input type="text" class="vm-secret" id="pskValue" autocomplete="off">'), [])

    def test_jmeno_v_jinem_formulari(self) -> None:
        html = '<form><input name="username"></form><form><input type="password" autocomplete="current-password"></form>'
        self.assertEqual(len(nalezy(html)), 1)


if __name__ == "__main__":
    unittest.main()
