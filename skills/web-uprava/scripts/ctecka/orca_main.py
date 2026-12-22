"""Orca z hlavní větve (`main`) pro test se čtečkou, sestavená do cache.

Orca z distribuce bývá o verze pozadu a nese chyby, které už jsou opravené
(Orca 50.3 občas neohlásí fokus v poli: událost posunu kurzoru zpracuje před
změnou fokusu; opraveno v main commitem e10fede z 2026-12-01). Test proto
používá poslední commit `main`, sestavený do
`${XDG_CACHE_HOME:-~/.cache}/web-kontroly/orca/<commit>/`:

- novější commit stáhne nejvýš jednou za `INTERVAL_DNI` dní (vývojová větev
  se mění denně a výsledek testu má jít zopakovat);
- commit, se kterým test celý prošel, si zapamatuje jako poslední dobrý
  (`stav.json`); když nový commit selže, `kontrola_ctecky.py` test zopakuje
  s posledním dobrým a rozliší chybu Orcy od chyby webu.

Systémovou Orcu uživatele nemění, nic neinstaluje do systému. Sestavení
potřebuje balíky `meson libatspi2.0-dev libatk-bridge2.0-dev python-gi-dev
itstool`; když chybí, `pripravit` vyhodí `NejdeSestavit` s důvodem.
"""

from __future__ import annotations

import dataclasses
import datetime
import json
import os
import pathlib
import shutil
import subprocess

ZDROJ = "https://gitlab.gnome.org/GNOME/orca.git"
INTERVAL_DNI = 7
SYSTEMOVA = pathlib.Path("/usr/bin/orca")


class NejdeSestavit(RuntimeError):
    """Orcu z main nejde stáhnout nebo sestavit; test pak běží se systémovou."""


@dataclasses.dataclass(frozen=True)
class Orca:
    """Spustitelná Orca: commit (u systémové `None`), program a prostředí."""

    commit: str | None
    program: pathlib.Path
    prefix: pathlib.Path | None = None

    @property
    def popis(self) -> str:
        return f"Orca main {self.commit[:10]}" if self.commit else f"systémová Orca ({self.program})"

    def prostredi(self) -> dict[str, str]:
        """Proměnné prostředí, aby Orca z cache našla svá schémata nastavení."""
        if self.prefix is None:
            return {}
        schemata = self.prefix / "share" / "glib-2.0" / "schemas"
        return {"GSETTINGS_SCHEMA_DIR": str(schemata)} if schemata.is_dir() else {}


def systemova() -> Orca:
    return Orca(None, SYSTEMOVA)


def _cache() -> pathlib.Path:
    zaklad = pathlib.Path(os.environ.get("XDG_CACHE_HOME") or pathlib.Path.home() / ".cache")
    return zaklad / "web-kontroly" / "orca"


def nacist_stav(cache: pathlib.Path) -> dict[str, str]:
    try:
        stav = json.loads((cache / "stav.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in stav.items() if isinstance(v, str)} if isinstance(stav, dict) else {}


def ulozit_stav(cache: pathlib.Path, stav: dict[str, str]) -> None:
    cache.mkdir(parents=True, exist_ok=True)
    docasny = cache / "stav.json.tmp"
    docasny.write_text(json.dumps(stav, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    docasny.replace(cache / "stav.json")


def je_cas_aktualizovat(stav: dict[str, str], dnes: datetime.date) -> bool:
    """Stáhnout novější main? Ano, když chybí záznam nebo uplynul interval."""
    try:
        posledni = datetime.date.fromisoformat(stav["kontrola"])
    except (KeyError, ValueError):
        return True
    return (dnes - posledni).days >= INTERVAL_DNI or "nejnovejsi" not in stav


def _nastroj(nazev: str) -> str:
    """Absolutní cesta k systémovému programu (ne z venvu ani z PATH projektu)."""
    cesta = shutil.which(nazev, path="/usr/bin:/bin")
    if cesta is None:
        raise NejdeSestavit(f"chybí {nazev} (sudo apt install meson libatspi2.0-dev "
                            "libatk-bridge2.0-dev python-gi-dev itstool)")
    return cesta


def _spustit(prikaz: list[str], cwd: pathlib.Path | None = None) -> str:
    # Systémový Python a jeho PyGObject musí meson najít jako první.
    env = {**os.environ, "PATH": "/usr/bin:/bin:" + os.environ.get("PATH", "")}
    hotovo = subprocess.run(prikaz, cwd=cwd, env=env, capture_output=True, text=True, check=False)
    if hotovo.returncode != 0:
        vypis = (hotovo.stdout + hotovo.stderr).strip().splitlines()[-8:]
        raise NejdeSestavit(f"{' '.join(prikaz[:3])} selhal:\n  " + "\n  ".join(vypis))
    return hotovo.stdout.strip()


def _posledni_commit(cache: pathlib.Path) -> str:
    git = cache / "git"
    if not (git / "HEAD").exists():
        _spustit([_nastroj("git"), "clone", "--bare", "--filter=blob:none", "--single-branch",
                  "--branch", "main", ZDROJ, str(git)])
    else:
        _spustit([_nastroj("git"), "--git-dir", str(git), "fetch", "--quiet", "origin", "+main:main"])
    return _spustit([_nastroj("git"), "--git-dir", str(git), "rev-parse", "main"])


def _program(prefix: pathlib.Path) -> pathlib.Path:
    return prefix / "bin" / "orca"


def sestavit(cache: pathlib.Path, commit: str) -> Orca:
    """Sestaví commit do `cache/<commit>/` (už sestavený přeskočí)."""
    prefix = cache / commit
    if _program(prefix).exists():
        return Orca(commit, _program(prefix), prefix)
    meson, git, tar = _nastroj("meson"), _nastroj("git"), _nastroj("tar")
    zdroj = cache / f"zdroj-{commit[:12]}"
    shutil.rmtree(zdroj, ignore_errors=True)
    zdroj.mkdir(parents=True)
    try:
        archiv = subprocess.run([git, "--git-dir", str(cache / "git"), "archive", commit],
                                capture_output=True, check=True).stdout
        subprocess.run([tar, "-x", "-C", str(zdroj)], input=archiv, check=True)
        _spustit([meson, "setup", "build", f"--prefix={prefix}", "-Dmathcat=false"], cwd=zdroj)
        _spustit([meson, "install", "-C", "build", "--quiet"], cwd=zdroj)
    except (subprocess.CalledProcessError, NejdeSestavit) as chyba:
        shutil.rmtree(prefix, ignore_errors=True)
        raise NejdeSestavit(str(chyba)) from chyba
    finally:
        shutil.rmtree(zdroj, ignore_errors=True)
    if not _program(prefix).exists():
        raise NejdeSestavit(f"sestavení nevytvořilo {_program(prefix)}")
    return Orca(commit, _program(prefix), prefix)


def pripravit(dnes: datetime.date | None = None) -> tuple[Orca, Orca | None]:
    """Orca pro test (nejnovější sestavený main) a poslední dobrá, je-li jiná."""
    cache = _cache()
    stav = nacist_stav(cache)
    dnes = dnes or datetime.date.today()
    if je_cas_aktualizovat(stav, dnes):
        try:
            stav["nejnovejsi"] = _posledni_commit(cache)
        except NejdeSestavit:
            # Bez sítě poslouží už sestavený commit; zkusí se to při dalším běhu.
            if "nejnovejsi" not in stav:
                raise
        else:
            stav["kontrola"] = dnes.isoformat()
            ulozit_stav(cache, stav)
    nova = sestavit(cache, stav["nejnovejsi"])
    dobry = stav.get("dobry")
    zaloha = sestavit(cache, dobry) if dobry and dobry != nova.commit else None
    _uklidit(cache, {c for c in (nova.commit, dobry) if c})
    return nova, zaloha


def zapsat_dobrou(orca: Orca) -> None:
    """Test s touto Orcou celý prošel: zapamatovat ji jako poslední dobrou."""
    if orca.commit is None:
        return
    cache = _cache()
    stav = nacist_stav(cache)
    if stav.get("dobry") != orca.commit:
        stav["dobry"] = orca.commit
        ulozit_stav(cache, stav)


def _uklidit(cache: pathlib.Path, ponechat: set[str]) -> None:
    """Smaže sestavení jiných commitů než nejnovějšího a posledního dobrého."""
    for adresar in cache.iterdir():
        if adresar.is_dir() and len(adresar.name) == 40 and adresar.name not in ponechat:
            shutil.rmtree(adresar, ignore_errors=True)
