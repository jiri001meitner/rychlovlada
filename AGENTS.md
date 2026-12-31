# Mandát a pokyny pro AI agenty — RychloVláďa

Tento soubor je v tomto repozitáři **jediný závazný zdroj pravdy pro pravidla
práce agenta i vývojáře**. Soubory `CLAUDE.md`, `GEMINI.md` a `COPILOT.md` jsou
symlinky na tento soubor.

______________________________________________________________________

## 1. Priorita instrukcí

Při práci v repozitáři se vždy řiď touto hierarchií:

1. **Tento soubor (`AGENTS.md`)** — závazná pravidla, bezpečnost, standardy
   kvality.
1. **Architektura webu (`ARCHITECTURE.md`)** — model tří vrstev, tok dat,
   komponenty, co je verzované a co generované.
1. **Katalog skillů (`skills/`)** — závazné postupy krok za krokem pro konkrétní
   opakované úkoly.
1. **Znalostní báze (`knowledge/` a `~/weby/knowledge/`)** — provozní gotchas,
   vyvarování se chybám, technické reálie.
1. **Popis projektu (`README.md`)** a konfigurace (`_config.yml`).
1. Obecné znalosti modelu.

______________________________________________________________________

## 2. Jazyk komunikace

- Se všemi uživateli, v kódu, v komentářích, v dokumentaci i v commit zprávách
  mluv a piš **výhradně česky**. Tato instrukce má nejvyšší prioritu.

______________________________________________________________________

## 3. Skilly (`skills/`)

**Než začneš pracovat, projdi složku `skills/`.** Obsahuje standardizované
a otestované postupy pro správu webu. Odpovídá-li zadání některému skillu, načti
jeho `SKILL.md` dříve, než začneš provádět změny.

- [`skills/aktualizace-oteviraci-doby/SKILL.md`](file:///home/medved/weby/rychlovlada/skills/aktualizace-oteviraci-doby/SKILL.md):
  Změna běžné otevírací doby: synchronní úprava textu a Schema.org
  `itemprop="openingHours"`, volitelně oznámení v `_posts/`.
- [`skills/nastaveni-dovolene/SKILL.md`](file:///home/medved/weby/rychlovlada/skills/nastaveni-dovolene/SKILL.md):
  Aktivace celozávodní dovolené či mimořádné odstávky
  v `_includes/dovolena.html` (Schema.org `specialOpeningHoursSpecification`)
  a její následná deaktivace.
- [`skills/pridani-aktuality/SKILL.md`](file:///home/medved/weby/rychlovlada/skills/pridani-aktuality/SKILL.md):
  Publikace nového článku v `_posts/`, správný frontmatter, vložení obrázku,
  includy pro kontakt a otevírací dobu.
- [`skills/aktualizace-frontend-knihoven/SKILL.md`](file:///home/medved/weby/rychlovlada/skills/aktualizace-frontend-knihoven/SKILL.md):
  Povýšení verzí Bootstrapu a šablony Clean Blog, kopírování do
  `assets/vendor/`, úprava relativního importu v SCSS.

Skill se řídí tímto souborem; při rozporu má přednost `AGENTS.md`.

______________________________________________________________________

## 4. Rychlá mapa provozních dat

Než začneš kód prohledávat a hádat naslepo, podívej se do této mapy (detail
v `ARCHITECTURE.md` a `knowledge/provozni-udaje-a-strukturovana-data.md`):

- **Otevírací doba:**
  [`_includes/working_day.html`](file:///home/medved/weby/rychlovlada/\_includes/working_day.html)
  - Vždy musí být synchronizován HTML text i atribut `itemprop="openingHours"`!
- **Dovolená:**
  [`_includes/dovolena.html`](file:///home/medved/weby/rychlovlada/\_includes/dovolena.html)
  - Odkomentovává se a zakomentovává uvnitř bloku `<!-- ... -->`.
- **Kontaktní identita (IČO, adresa, telefony, GPS):**
  [`_config.yml`](file:///home/medved/weby/rychlovlada/\_config.yml)
  - V šablonách se zobrazuje přes
    [`_includes/h-card.html`](file:///home/medved/weby/rychlovlada/\_includes/h-card.html).
- **E-mail:**
  [`_includes/h-card.html`](file:///home/medved/weby/rychlovlada/\_includes/h-card.html)
  - Je chráněn proti robotům sestavováním v JavaScriptu při kliku.
- **Služby:**
  [`sluzby.html`](file:///home/medved/weby/rychlovlada/sluzby.html)
  a
  [`_includes/h-card.html`](file:///home/medved/weby/rychlovlada/\_includes/h-card.html).
- **Aktuality:** [`_posts/`](file:///home/medved/weby/rychlovlada/\_posts/).

______________________________________________________________________

## 5. Znalostní báze

### Projektová báze `knowledge/`

Zde se evidují provozní a vývojářské poznatky vázané na tento web (rejstřík
v `knowledge/INDEX.md`).

- **Neukládej poznatky do svého soukromého profilu** (`~/.gemini/`, `~/.claude/`
  apod.) — ostatní agenti ani vývojáři by je neviděli.
- Při zjištění netriviální skutečnosti nebo gotcha přidej soubor do
  `knowledge/<tema>.md` a zaregistruj ho do `knowledge/INDEX.md`.

### Sdílená báze pro všechny weby `~/weby/knowledge/`

Poznatky platné obecně (Google Firemní profil, SEO pravidla, správa vyhledávačů)
patří do sdílené báze `~/weby/knowledge/` (rejstřík
`~/weby/knowledge/INDEX.md`).

- Před zahájením rešerše hledej: `rg <téma> ~/weby/knowledge/`.

### Nápady `~/weby/ideas/`

Nápady na projekty a rozšíření, které ještě nejsou zralé, jsou
v **`~/weby/ideas/`** (symlink na `~/linuxadm/ideas/`, pravidla v kapitole 12
tamního `AGENTS.md`).

- **Před prací hledej:** `rg <téma> ~/weby/ideas/`. Když se nápad hodí k zadání
  nebo má nově splněnou sekci „Na co čeká“, upozorni na něj uživatele. Sám ho
  nerealizuj.
- **Nápad mimo zadání** navrhni zapsat do `~/weby/ideas/` podle šablony
  v `~/weby/ideas/INDEX.md`.

______________________________________________________________________

## 6. Frontendový stack a vendorované knihovny

Web **nepoužívá `node_modules` za běhu**:

- **Vendorované v `assets/vendor/`**: Bootstrap 5 a Clean Blog (SCSS se
  kompiluje do `assets/main.css` přes `_sass/styles.scss`), Bootstrap JS.
  Nová třída Bootstrapu v šabloně potřebuje svou část v `_sass/_zaklad.scss`.
- **Z cizích serverů se nenačítá nic** (skripty, styly ani písma); jediná
  výjimka je vlastní Matomo.
- `package.json` slouží pouze jako záznam verzí.
- **Vlastní skripty jsou v TypeScriptu** v `_ts/`; do `assets/*.js`
  (ignorováno gitem) je překládá `scripts/typescript/sestav.sh` v CI
  i ve `scripts/check.sh` (skill `typescript`).
- Kompilace stylů vyžaduje **Dart Sass** (`sass-embedded` +
  `jekyll-sass-converter 3.x`). Deprecation warningy z Bootstrapu neumlčuj.

______________________________________________________________________

## 7. Závazná pravidla pro provádění změn

1. **Reálné ověření změn webu a vstupů sestavení:**

   Spusť `bundle exec jekyll build` a ověř, že web projde sestavením bez chyb.

   Neodhaduj výsledek, reálně ho zkontroluj ve vygenerovaném `_site/`.
1. **Generovaný výstup se neupravuje ručně:**

   Složka `_site/` je výstup kompilace, změny patří výhradně do zdrojů.
1. **Pravidlo pro `exclude` v `_config.yml`:**

   Jakýkoli nový interní soubor nebo složka (např. `skills/`, `knowledge/`,
   `.md` dokumentace) **musí být zapsána v `exclude:` v `_config.yml`**.

   Po sestavení ověř, že se interní soubory nedostaly do `_site/`:

   ```bash
     ls _site/*.md _site/knowledge _site/skills 2>/dev/null  # musí být prázdné
   ```

1. **Co je deprecated nebo po EOL, to nepoužíváme:**

   Varování se neumlčují (`quiet_deps`, `silence_deprecations`). Deprecation
   je oznámený termín rozbití.
1. **Vizuální změny ověřuj proti předchozímu stavu:**

   U layoutových a stylových zásahů porovnej stav před a po (např. přes git
   worktree s `main` nebo screenshoty).

## Weby: standardy a fakta projektu

Pro web platí závazné standardy `~/weby/knowledge/standardy/` (rozcestník
`INDEX.md`, vždy `zakladni-pravidla.md`); změny webu se dělají podle skillu
`web-uprava`, nové rozhraní podle `web-zalozeni`, úplné ověření před vydáním
podle `web-overeni`. Přísnější pravidla tohoto souboru mají přednost.
Skilly `web-*` a strážce `scripts/agent_guard/` jsou kopie z linuxadm
(`linuxadm/scripts/agent_guard/rozvoz.py`) a samostatně se neupravují.

### Fakta projektu

Podle `~/weby/knowledge/standardy/fakta-projektu-sablona.md`, převzato
2026-11-27; neověřené položky jsou `UNKNOWN`.

- Typ: obsahový web
- Kanonický origin: `https://rychlovlada.cz` (`_config.yml`)
- Politika koncového lomítka a zda ji vynucuje Caddy: UNKNOWN
- Jazyk(y) a schéma URL podle jazyka: čeština (`lang="cs"`)
- Umístění dat SSOT: `_data/` (UNKNOWN, zda úplné)
- Příkazy build / dev / test / lint: Jekyll; přesné příkazy UNKNOWN
- Správa infrastruktury: mimo repozitář (Caddy a hlavičky; umístění konfigurace
  UNKNOWN)
- Hlavička CSP: UNKNOWN
- Přesměrování spravuje Caddy: UNKNOWN
- Určená písma: Lora (text), Open Sans (titulky, navigace), z `assets/fonts/`
  (`_sass/_fonts.scss`); ikony jsou SVG v `_includes/ikona.html`.
  Google Fonts a jiné cizí služby písem jsou zakázané (rozhodl uživatel
  2026-12-31). Ověřuje `scripts/check.sh`
- Schválené služby třetích stran: NONE (Google Analytics, Microsoft Clarity
  a jsDelivr odebrané, rozhodl uživatel 2026-12-31)
- Analytika: vlastní Matomo bez cookies přes `https://m1.itislove.cz/`
  (`idsite = 9`, `_ts/analytics.ts`), jen na ostré doméně
- Oznámení vyhledávačům: IndexNow a Seznam po každém nasazení
  (`notify-search-engines.yml`, adresy vybírá `scripts/zmenene-adresy.sh`)
- Značky zástupného textu pro detekci při buildu: UNKNOWN
- Platné právo nad rámec výchozího: UNKNOWN

______________________________________________________________________

## Ověřování podle dopadu změny

- Rozsah kontrol určuj podle skutečného dopadu a vstupů sestavení,
  nikoli jen podle přípony souboru.
- Změna pouze projektové dokumentace, která se nepoužívá při běhu ani
  nevstupuje do publikovaného výstupu, vyžaduje kontrolu obsahu, formátu,
  odkazů a diffu. Kvůli ní nespouštěj build aplikace nebo image,
  regeneraci PDF či assetů ani integrační a E2E testy aplikace.
- Při změně kódu, závislostí, konfigurace, šablon, publikovaného obsahu
  nebo souborů používaných při běhu proveď odpovídající testy a sestavení
  podle pravidel projektu. Markdown používaný jako webový obsah nebo
  produkční prompt či instrukce není automaticky pouhá dokumentace.
- Již ověřený artefakt lze převzít jen tehdy, pokud existující vydávací
  postup prokáže shodné vstupy sestavení a dohledatelný původ artefaktu.
  Toto pravidlo samo nezavádí nový release systém.
