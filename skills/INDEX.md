# Katalog skillů — index

Rozcestník postupů. Odpovídá-li zadání položce, načti její `SKILL.md` dřív,
než začneš provádět změny.

- [web-uprava/](web-uprava/SKILL.md): Měníš web nebo webové rozhraní: HTML,
  CSS/SCSS, šablony (`.html.j2`, Astro, Jekyll), komponenty, obsah stránek,
  formuláře, obrázky, metadata. Načte závazné standardy
  `knowledge/weby/standardy/` (vždy `zakladni-pravidla.md`, další moduly podle
  seznamu v `INDEX.md`), fakta projektu a přiměřené ověření; strážce bez nich
  úpravu nepustí. Sdílený skill, kopie ve webových projektech.
- [web-zalozeni/](web-zalozeni/SKILL.md): Zakládáš web, webovou aplikaci nebo
  webové rozhraní (i v existujícím projektu), spouštíš `npm create`,
  `create-astro`, `jekyll new`. Fakta projektu do `AGENTS.md`, SSOT, detekce
  zástupných údajů, ověřovací nástroje a kontrola toho, na co se zapomíná
  (Matomo, zásady, značka, oznámení vyhledávačům: `kontrola_zakladu.py`).
  Sdílený skill.
- [web-overeni/](web-overeni/SKILL.md): Úplné ověření webu, jen na výslovný
  pokyn uživatele (před prvním vydáním, po velké změně architektury
  a u formulářů, objednávek, plateb a přihlášení ho navrhni); spouštíš
  Lighthouse; chystáš se tvrdit, že je web připravený k vydání. Zpráva PASS /
  FAIL / NOT TESTED / NOT APPLICABLE. Sdílený skill.
- [cekani-na-ci/](cekani-na-ci/SKILL.md): Chystáš `git push` (i do jiného
  projektu, rozvoz strážce) nebo čekáš na výsledek CI. Před pushem kontroly cíle
  (`scripts/check.sh`), push s doslovnou cestou, po pushi
  `gh run watch <id> --exit-status` každého běhu; strážce nepustí konec práce,
  dokud CI neskončí úspěchem („CI commitu … běží“, „… selhalo“). Změna webu
  jde pak hned bez ptaní na test („Změna webu není na testu“).
- [aktualni-verze/](aktualni-verze/SKILL.md): Zapisuješ nebo měníš verzi
  čehokoli (akce `uses: …@vN`, `requirements*.txt`, image, kolekce, balíky),
  nebo zjistíš zastaralou verzi („Node.js 20 is deprecated“). Vždy nejvyšší
  dostupná verze k dnešku, ověřená u zdroje, ne z paměti; zastaralé se hned
  povýší; ověření `scripts/agent_guard/versions.py` vyžaduje strážce.
- [modularita/](modularita/SKILL.md): Píšeš nebo upravuješ soubor programu (kód,
  šablona, CSS, HTML), nebo strážce hlásí „měl … řádků (limit 200“, „Soubor
  přesahuje limit délky“. Soubor programu má nejvýše 200 řádků, delší se rozdělí
  na moduly; platí ve všech projektech kromě převzatých cizích souborů
  (`vendor/`, `node_modules/`). Výjimky v `modularita-vyjimky.txt` zapisuje jen
  uživatel osobně. Vynucuje strážce (`max_lines`) a `.githooks/pre-commit`.
  Sdílený skill, kopie ve všech projektech.
- [povyseni-image-docker/](povyseni-image-docker/SKILL.md): Ptáš se, zda jsou
  image v Dockeru aktuální a zda z nich kontejnery skutečně běží, měníš
  `Dockerfile` nebo `docker-compose*.yml`, povyšuješ Alpine, Node nebo databázi
  (PostgreSQL, MariaDB, Redis), nebo vidíš „běží starší artefakt než v registru“
  či `database files are incompatible with server`. Kontrola tagů
  (`versions.py`) a běžících kontejnerů (`scripts/image_stav.py`), ověřená
  záloha, přechod hlavní verze do nového svazku, porovnání počtů řádků. Sdílený
  skill.
- [typescript/](typescript/SKILL.md): Zakládáš skript nebo klientský kód,
  převádíš JavaScript, měníš `tsconfig.json`, nebo strážce hlásí „takový soubor
  smí vzniknout jen při sestavení“. Vlastní kód je v TypeScriptu; `.js`, `.mjs`,
  `.cjs` a `.jsx` jen jako výstup sestavení ignorovaný gitem nebo převzatý
  soubor. Sdílený skill, kopie ve všech projektech.
- [web-migrace/](web-migrace/SKILL.md): Přepisuješ web z WordPressu nebo
  jiného CMS do Astra, nebo přebíráš migraci od jiného agenta. Staré adresy
  včetně obrázků z `wp-content`, mrtvé upoutávky, chyby exportu. Doplňuje
  `web-zalozeni`. Sdílený skill.
