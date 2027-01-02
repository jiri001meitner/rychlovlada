---
name: web-uprava
description: "Každá změna webu nebo webového rozhraní: HTML, CSS/SCSS, šablony (Astro, Jekyll, Jinja2 .html.j2), komponenty JSX/TSX/Vue/Svelte, obsah stránek, formuláře, obrázky, fonty, metadata a strukturovaná data. Použij vždy, než takový soubor upravíš, i u drobné opravy vzhledu nebo textu. Vybere, které závazné standardy (přístupnost WCAG 2.2 AA, SEO, výkon, CSP, GDPR a české právo) se na změnu vztahují, a přiměřené ověření, včetně testu se skutečnou čtečkou obrazovky (Orca, `spust_ctecku.sh`, `check:ctecka`)."
metadata:
  guard:
    paths:
      - "**/*.html"
      - "**/*.htm"
      - "**/*.html.j2"
      - "**/*.css"
      - "**/*.scss"
      - "**/*.astro"
      - "**/*.jsx"
      - "**/*.tsx"
      - "**/*.vue"
      - "**/*.svelte"
      - "**/*.njk"
      - "**/*.liquid"
      - "**/src/data/**/*.json"
      - "**/brand/tokens.json"
      - "**/brand/brand-guidelines.md"
      - "**/brand/logo/**"
      - "**/brand/fonts/**"
      - "**/*.woff2"
      - "**/*.woff"
      - "**/*.ttf"
      - "**/*.otf"
    requires:
      - "~/weby/knowledge/standardy/zakladni-pravidla.md"
      - "~/weby/knowledge/standardy/INDEX.md"
    revision:
      - file: "~/weby/knowledge/standardy/INDEX.md"
        pattern: 'Revize nejpozději: (\d{4}-\d{2}-\d{2})'
        message: "Postup úplné revize: skills/revize-standardu-webu/SKILL.md (v linuxadm). Lhůtu bez revize smí odložit jen uživatel."
      - file: "~/weby/knowledge/standardy/INDEX.md"
        pattern: 'Kontrola zdrojů nejpozději: (\d{4}-\d{2}-\d{2})'
        message: "Postup měsíční kontroly zdrojů: skills/revize-standardu-webu/SKILL.md, oddíl Měsíční kontrola zdrojů (v linuxadm). Lhůtu bez kontroly smí odložit jen uživatel."
    verify:
      - paths:
          - "**/*.css"
          - "**/*.scss"
          - "**/*.woff2"
          - "**/*.woff"
          - "**/*.ttf"
          - "**/*.otf"
          - {glob: "**/*.html", contains: "font-family|@font-face"}
          - {glob: "**/*.html.j2", contains: "font-family|@font-face"}
          - {glob: "**/*.astro", contains: "font-family|@font-face"}
          - {glob: "**/*.vue", contains: "font-family|@font-face"}
          - {glob: "**/*.svelte", contains: "font-family|@font-face"}
          - {glob: "**/*.jsx", contains: "font-family|@font-face"}
          - {glob: "**/*.tsx", contains: "font-family|@font-face"}
        commands: ['kontrola_pisem\.py', 'spust_kontroly\.sh', 'check:pisma', '\bpisma\.py\b']
        message: "spusť kontrolu písem v obou variantách (skill web-uprava, oddíl 4: kontrola_pisem.py, npm run check:pisma, u vpn-manageru pisma.py)"
      - paths:
          - {glob: "**/*.html", contains: "<(script|link|iframe|img|source|video|audio|embed|object)\\b[^>]*\\b(src|href)\\s*=\\s*[\"']?(https?:)?//"}
          - {glob: "**/*.html.j2", contains: "<(script|link|iframe|img|source|video|audio|embed|object)\\b[^>]*\\b(src|href)\\s*=\\s*[\"']?(https?:)?//"}
          - {glob: "**/*.astro", contains: "<(script|link|iframe|img|source|video|audio|embed|object)\\b[^>]*\\b(src|href)\\s*=\\s*[\"']?(https?:)?//"}
          - {glob: "**/*.njk", contains: "<(script|link|iframe|img|source|video|audio|embed|object)\\b[^>]*\\b(src|href)\\s*=\\s*[\"']?(https?:)?//"}
          - {glob: "**/*.liquid", contains: "<(script|link|iframe|img|source|video|audio|embed|object)\\b[^>]*\\b(src|href)\\s*=\\s*[\"']?(https?:)?//"}
          - {glob: "**/*.jsx", contains: "<(script|link|iframe|img|source|video|audio|embed|object)\\b[^>]*\\b(src|href)\\s*=\\s*[\"']?(https?:)?//"}
          - {glob: "**/*.tsx", contains: "<(script|link|iframe|img|source|video|audio|embed|object)\\b[^>]*\\b(src|href)\\s*=\\s*[\"']?(https?:)?//"}
          - {glob: "**/*.vue", contains: "<(script|link|iframe|img|source|video|audio|embed|object)\\b[^>]*\\b(src|href)\\s*=\\s*[\"']?(https?:)?//"}
          - {glob: "**/*.svelte", contains: "<(script|link|iframe|img|source|video|audio|embed|object)\\b[^>]*\\b(src|href)\\s*=\\s*[\"']?(https?:)?//"}
          - {glob: "**/*.css", contains: "@import\\s+(url\\()?[\"']?(https?:)?//"}
        commands: ['kontrola_puvodu\.py', 'spust_kontroly\.sh', 'check:pisma', '\bpuvod\.py\b']
        message: "spusť kontrolu původu zdrojů (skill web-uprava, oddíl 4: kontrola_puvodu.py, npm run check:pisma, u vpn-manageru puvod.py)"
      - paths:
          - "**/*.css"
          - "**/*.scss"
          - {glob: "**/*.astro", contains: "<style|style="}
          - {glob: "**/*.html", contains: "<style|style="}
          - {glob: "**/*.vue", contains: "<style|style="}
          - {glob: "**/*.svelte", contains: "<style|style="}
        commands: ['spust_stylelint\.sh', 'check:css']
        message: "spusť kontrolu jednotek a zápisu CSS (skill web-uprava, oddíl 4: stylelint/spust_stylelint.sh, npm run check:css)"
      - paths:
          - "**/*.css"
          - "**/*.scss"
          - {glob: "**/*.astro", contains: "<style|<script|import .*\\.(css|ts|js)"}
          - {glob: "**/*.vue", contains: "<style|<script"}
          - {glob: "**/*.svelte", contains: "<style|<script"}
          - "**/src/**/*.ts"
          - "**/src/**/*.js"
        commands: ['spust_rozdeleni\.sh', 'kontrola_rozdeleni\.py', '\brozdeleni\.py\b', 'check:rozdeleni']
        message: "spusť kontrolu, že stránka načítá jen své CSS a JS (skill web-uprava, oddíl 4: spust_rozdeleni.sh nad sestaveným webem, npm run check:rozdeleni, u vpn-manageru rozdeleni.py)"
      - paths:
          - "**/src/**/*.astro"
          - "**/src/**/*.tsx"
          - "**/src/**/*.jsx"
          - "**/src/**/*.ts"
          - "**/src/data/**/*.json"
        commands: ['spust_texty\.sh', 'check:texty']
        message: "spusť kontrolu, že texty jsou v datech a jdou přeložit (skill web-uprava, oddíl 4: texty/spust_texty.sh, npm run check:texty)"
      - paths:
          - "**/brand/tokens.json"
          - "**/brand/brand-guidelines.md"
          - "**/brand/logo/**"
          - "**/brand/fonts/**"
        commands: ['kontrola_znacky\.py', 'kontrola_zakladu\.py', 'check:zaklad']
        message: "spusť kontrolu značky a tokenů (standard znacka.md: kontrola_znacky.py, kontrola_zakladu.py nebo npm run check:zaklad)"
      - paths:
          - "**/llms.txt.ts"
          - "**/llms.txt"
          - "**/robots.txt.ts"
          - "**/robots.txt"
          - "**/scripts/postbuild.*"
        commands: ['kontrola_llms\.py', 'check:llms']
        message: "spusť kontrolu llms.txt, llms-full.txt a robots.txt nad sestaveným webem (skill web-uprava, oddíl 4: kontrola_llms.py, npm run check:llms)"
      - paths:
          - "**/astro.config.*"
          - "**/_config.yml"
          - "**/patch-sitemap.*"
        commands: ['kontrola_sitemapy\.py']
        message: "spusť kontrolu <lastmod> v sitemapách nad sestaveným webem (skill web-uprava, oddíl 4: kontrola_sitemapy.py)"
      - paths:
          - "**/postbuild.*"
          - "**/build-images.*"
          - {glob: "**/*.astro", contains: "<img\\b|<picture\\b|<ResponsivePicture\\b"}
          - {glob: "**/*.html", contains: "<img\\b|<picture\\b"}
        commands: ['kontrola_medii\.py', 'check:medii']
        message: "spusť kontrolu srcset/sizes, AVIF s náhradou WebP a předkomprese .zst/.br/.gz nad sestaveným webem (skill web-uprava, oddíl 4: kontrola_medii.py)"
      - paths:
          - "**/postbuild.*"
          - "**/build-images.*"
          - {glob: "**/*.astro", contains: "<img\\b|<picture\\b|<ResponsivePicture\\b|loading="}
          - {glob: "**/*.html", contains: "<img\\b|<picture\\b"}
        commands: ['otisky_medii\.py', 'check:otisky']
        message: "spusť kontrolu, že žádný obrázek po obnovení stránky neproblikne (skill web-uprava, oddíl 4: otisky_medii.py dist --kontrola, npm run check:otisky)"
      - paths:
          - "**/roles/*_web/templates/*.caddy.j2"
        commands: ['spust_mezipamet\.sh', 'kontrola_mezipameti\.py']
        message: "nasaď roli a spusť kontrolu mezipaměti na nasazeném webu (skill web-uprava, oddíl 4: spust_mezipamet.sh https://<test>/)"
      - paths:
          - {glob: "**/*.html", contains: "aria-live|aria-modal|aria-label|<dialog\\b|role=\"(dialog|alertdialog|alert|status|menu|tab|tablist)\""}
          - {glob: "**/*.html.j2", contains: "aria-live|aria-modal|aria-label|<dialog\\b|role=\"(dialog|alertdialog|alert|status|menu|tab|tablist)\""}
          - {glob: "**/*.astro", contains: "aria-live|aria-modal|aria-label|<dialog\\b|role=\"(dialog|alertdialog|alert|status|menu|tab|tablist)\""}
          - {glob: "**/*.jsx", contains: "aria-live|aria-modal|aria-label|<dialog\\b|role=\"(dialog|alertdialog|alert|status|menu|tab|tablist)\""}
          - {glob: "**/*.tsx", contains: "aria-live|aria-modal|aria-label|<dialog\\b|role=\"(dialog|alertdialog|alert|status|menu|tab|tablist)\""}
          - {glob: "**/*.vue", contains: "aria-live|aria-modal|aria-label|<dialog\\b|role=\"(dialog|alertdialog|alert|status|menu|tab|tablist)\""}
          - {glob: "**/*.svelte", contains: "aria-live|aria-modal|aria-label|<dialog\\b|role=\"(dialog|alertdialog|alert|status|menu|tab|tablist)\""}
          - "**/ctecka.json"
        commands: ['kontrola_ctecky\.py', 'spust_ctecku\.sh', 'check:ctecka', '\bctecka\.py\b']
        message: "spusť test se čtečkou obrazovky (skill web-uprava, oddíl 4: spust_ctecku.sh se scénářem projektu, npm run check:ctecka, u vpn-manageru ctecka.py)"
---

# Úprava webu nebo webového rozhraní

Normativní pravidla jsou v `~/weby/knowledge/standardy/` (v linuxadm
`knowledge/weby/standardy/`). Tento skill je **neopakuje**, jen říká, jak
s nimi pracovat. Při rozporu platí standardy; mají-li projektová pravidla
v `AGENTS.md` přísnější požadavek, platí ten.

## 1. Načti pravidla

1. `zakladni-pravidla.md` a `INDEX.md` (strážce bez nich změnu nepustí).
1. Podle seznamu „Co načíst podle úlohy“ v `INDEX.md` načti moduly, kterých
   se změna týká. Spadá-li do více položek, načti moduly ze všech.

## 2. Zjisti fakta projektu

Najdi v `AGENTS.md` projektu sekci „Fakta projektu“ (u linuxadm v README
role, na kterou `AGENTS.md` odkazuje). Potřebuješ hlavně správu
infrastruktury, umístění SSOT, CSP, jazyk a příkazy.

- Chybí fakt, který úloha potřebuje (např. CSP u změny skriptů): nahlas ho
  uživateli a nehádej. Bez něj je příslušná kontrola NOT TESTED.
- Chybí celá sekce: nahlas to a navrhni její doplnění podle
  `fakta-projektu-sablona.md`. Bez souhlasu ji nevyplňuj odhadem.

## 3. Proveď změnu

- Než začneš, projdi existující komponenty, tokeny a konvence projektu
  (kázeň změn v `zakladni-pravidla.md`).
- Text pro návštěvníka nepiš do šablony ani skriptu, ale do dat jazyka,
  a to tak, aby šel přeložit: celá věta s pojmenovanými místy, žádné lepení
  z kousků (`vicejazycnost.md`). Upravuješ-li
  starší text, který je ještě v šabloně, přesuň ho při tom do dat. Má-li web
  víc jazyků, změň text ve všech.
- Měníš-li barvy, písma, loga, ikony nebo sdílecí obrázek, nejdřív uprav
  zdroj v `brand/` (standard `znacka.md`), pak synchronizuj odvozené
  soubory a spusť test shody s CSS i kontrastů.
- Obchodní údaje ber jen ze SSOT. Chybějící údaj nahlas, nevymýšlej ho.
- Infrastrukturu (Caddy, hlavičky, přesměrování) měň jen tam, kde to
  dovolují fakta projektu a hranice infrastruktury.

## 4. Ověř přiměřeně

Testuje se jen to, co se změnilo: spusť kontroly, které se týkají změny
(oddíl „Přiměřenost“ v `overovani.md`), existujícími nástroji projektu.
Má-li projekt vlastní ověřovací skill (např. `test-ui-vpn-manager`,
`verify-admin-ui`), postupuj podle něj. Úplný protokol (skill
`web-overeni`) ani úplnou sadu testů projektu (`npm run verify`)
nespouštěj bez výslovného pokynu uživatele; před prvním vydáním, po velké
architektonické změně a u kritických procesů je jen navrhni.

**Písma** (pravidla v `architektura-a-vykon.md`, oddíl Fonty): po změně
CSS, souborů písem nebo `font-family` spusť kontrolu obou variant, určená
písma jdou z původu webu (žádná služba třetí strany), načtou se a vykreslují,
a náhradní písmo nerozbije vzhled:

```bash
# jednou
python3 -m venv /tmp/pwvenv && /tmp/pwvenv/bin/pip install -q playwright
/tmp/pwvenv/bin/python skills/web-uprava/scripts/kontrola_pisem.py \
  http://127.0.0.1:<port>/ --expect "Archivo,Martian Mono" --out <snímky>
```

- Proti sestavenému webu přes HTTP server, ne `file://` (absolutní cesty
  `/fonts/…` by se nenačetly).
- Skript spouští Chromium bez fontů uživatele (vlastní `FONTCONFIG_FILE`),
  proto nevadí, že má vývojář písma značky nainstalovaná.
- Web s přihlášením volá `run()` z vlastního obalu (vzor
  `skills/test-ui-vpn-manager/scripts/pisma.py`).
- Snímky obou variant (`*_pisma.png`, `*_nahradni.png`) si prohlédni.
- **Přetékání do strany** (`pristupnost.md`, přeformátování): stránka ani
  její část (tabulka, karta) se na žádné šířce 320–3840 px nesmí posouvat
  do strany. Po změně rozvržení, tabulky nebo šablony spusť
  `kontrola_preteceni.py URL … [--storage-state <soubor>]` (v
  `spust_kontroly.sh` běží sama). Měření, které se jen vypíše, není test:
  každá kontrola, kterou píšeš, musí nález hlásit jako chybu. Aplikace
  s daty z API volá `nalezy(page)` z vlastního testu s nejhoršími daty
  (vzor `skills/test-ui-vpn-manager/scripts/resp.py`, `resp_stress.py`).
- **Stálé záhlaví** (`architektura-a-vykon.md`, Podpora prohlížečů
  a CSS): povinné u každého webu. Záhlaví a zápatí nesmí při přechodu mezi
  stránkami uskočit; po změně rozvržení nebo stylů jedné stránky spusť
  `kontrola_zahlavi.py URL URL …` přes všechny šablony včetně krátké
  stránky (v `spust_kontroly.sh` běží sama a přidá si `/404.html`).
- **Přechod mezi stránkami bez probliknutí** (`architektura-a-vykon.md`,
  Podpora prohlížečů a CSS): povinné u každého webu a každé stránky. Po změně
  společných stylů nebo šablony spusť
  `python3 -I skills/web-uprava/scripts/kontrola_prechodu.py dist`
  (v `spust_kontroly.sh` běží nad sestaveným webem sama). Čte CSS, neměří:
  probliknutí závisí na zátěži počítače. Aplikaci bez sestaveného webu
  nevidí, tam pravidlo ověř čtením stylů.
- **Pole s heslem** (`html-semantika.md`, Formuláře): `type="password"` jen
  pro heslo účtu; klíče, tokeny a PSK jsou textové pole maskované přes CSS
  s okem. Po změně formuláře nebo pole s tajemstvím spusť
  `python3 -I skills/web-uprava/scripts/kontrola_hesel.py <dist|šablony>`
  (v `spust_kontroly.sh` běží nad sestaveným webem sama). Aplikace
  s přihlášením ji volá nad DOM z vlastního testu (vzor
  `skills/test-ui-vpn-manager/scripts/reveal.py`, hlídá i změnu typu za běhu).
- **Původ zdrojů** (`bezpecnost.md`): po přidání externího odkazu
  (`src`/`href` na `https://…`, `@import`) a před vydáním spusť
  `kontrola_puvodu.py URL …`, případně s volbami
  `--allow-origin <vlastní CDN>` a `--allow-service <schválená služba>`.
  Obě volby ber jen z faktů projektu; službu, která tam není (např.
  reCAPTCHA), nepřidávej do příkazu, ale nahlas uživateli.
- **V testech projektu** obě kontroly spouští `spust_kontroly.sh` nad sestaveným
  webem (vlastní HTTP server, venv s Playwrightem podle
  `scripts/requirements.txt` v `~/.cache/web-kontroly`):
  `bash skills/web-uprava/scripts/spust_kontroly.sh dist --expect "…"
  --pages "/ /cs/"`
  jako `npm run check:pisma` ve `verify` a v `scripts/nasadit.sh` po
  přepnutí testu (hlídá `check:zaklad`). Text s písmem bez
  souboru na webu (`system-ui`, `monospace` …) je chyba bez výjimky,
  oprav ho ve webu. Určená písma, vlastní CDN a schválené
  služby ber z faktů projektu. Chybí-li krok v testech projektu, nahlas to
  a doplň ho.
- **Aplikace s přihlášením** (bez sestaveného webu): místo adresáře předej
  adresu běžící aplikace a přihlášenou relaci `--storage-state <soubor>`
  (Playwright `storageState` z e2e testu projektu, soubor 0600, po testu smazat;
  vzor `~/docker/vouchers/skills/verify-admin-ui/examples/pisma-e2e.ts`).

**Jednotky a zápis CSS** (pravidla v `architektura-a-vykon.md`, oddíl
Jednotky a typografie): po změně CSS nebo stylů v šablonách spusť

```bash
bash skills/web-uprava/scripts/stylelint/spust_stylelint.sh \
  'src/**/*.{css,astro}'
```

- Hlídá `px` mimo čáry, stíny, rozmazání a minimální velikost cílů, `vh`,
  jednotky `font-size`, `line-height`, `letter-spacing`, breakpointy
  v `em` se zápisem rozsahu (`@media (width <= 40em)`), i ve `style="…"`.
- Výjimka jen komentářem s důvodem podle standardu
  (`/* stylelint-disable-next-line unit-disallowed-list -- tloušťka čáry */`);
  komentář bez důvodu nebo zbytečný je chyba. Kontrolu neoslabuj
  v projektu, chybné pravidlo oprav v `stylelint/standardy.ts` v linuxadm.
- Styly skládané ve skriptu (`style={`…`}`, `element.style`) kontrola
  nevidí; hodnoty tam patří do custom properties v CSS.
- **V testech projektu** jako `npm run check:css` ve `verify`.
- **Porovnání vzhledu** před a po změně (převod jednotek, refaktoring
  CSS): jedna stránka za každou šablonu ve třech šířkách stačí, snímky
  souběžně. Zjištěná změna není automaticky chyba: vyhodnoť, jestli se
  vzhled v některém ohledu zhoršil (u změny rozvržení nezávislým UX
  recenzentem). Moderní zápis podle standardu (jednotky, rozsahy, tokeny)
  je povinný vždy: zhoršení se řeší přepracováním kódu tak, aby výsledek
  byl lepší a zároveň správně zapsaný, nikdy návratem ke starému zápisu
  (`px`). Rozdíl jen v líně načtených obrázcích nebo animaci není změna.

**Texty v datech a přeložitelné** (pravidla v `architektura-a-vykon.md`,
Oddělení dat, logiky a vzhledu): po změně šablony, skriptu nebo dat spusť

```bash
bash skills/web-uprava/scripts/texty/spust_texty.sh .        # jen přidané
bash skills/web-uprava/scripts/texty/spust_texty.sh . --vse  # celý web
```

- Bez `--vse` hlásí jen texty, které v kódu přibyly proti pushnutému stavu,
  hodí se během převodu. V `check:texty` MUSÍ být u každého webu `--vse`
  (hlídá `check:zaklad`), převod starších textů se neodkládá.
- `--vse` navíc hlídá, že společné údaje `src/data/*.json` neobsahují texty,
  že existuje seznam `src/data/jazyky.ts` a složka výchozího jazyka (první
  v `LOCALES`) a že texty jazyků jsou v `.ts`.
- Vždy hlídá výpočty v souborech s texty, věty lepené z kousků (mezera na
  kraji textu) a u více jazyků stejné soubory, klíče a místa `{klíč}`.
- `--neprekladat title,label` jmenuje klíče s údaji, které se nepřekládají
  (názvy citovaných článků), `--volne titulky` klíče, které si jazyk člení
  sám. Text tím neschovávej.
- Nepozná větu složenou v kódu z celých slov, rozhodování podle textu,
  tvary podle počtu ani význam překladu: to ověř čtením.
- Jiné šablony než Astro a JSX (Jekyll, Jinja2, Vue) neumí, tam platí
  pravidlo stejně a ověřuje se čtením (NOT TESTED).
- **V testech projektu** jako `npm run check:texty` ve `verify` a v CI.

**CSS a JS jen tam, kde jsou potřeba** (pravidlo v
`architektura-a-vykon.md`, Vykreslování a JavaScript): po změně stylů,
skriptů nebo jejich importů spusť nad sestaveným webem

```bash
bash skills/web-uprava/scripts/spust_rozdeleni.sh dist
```

- Hlásí pravidlo CSS, které na stránce nemůže nic vybrat (třída, id ani
  atribut není v HTML, ve vazbě Vue nebo Alpine `:class`, `v-bind:`,
  `x-bind:` ani ve skriptech stránky), a skript, který na
  stránce nenajde žádný ze svých prvků. Stránky se stejným nálezem
  vypíše jednou, takže je vidět šablona.
- Náprava je přesun stylu nebo skriptu ke komponentě, ne výjimka.
  `--ignore 'REGEX'` jen pro stav, který statická analýza nevidí
  (třída z odpovědi API), s důvodem v `package.json` projektu.
- **V testech projektu** jako `npm run check:rozdeleni` ve `verify` po buildu.
- **Aplikace bez sestaveného webu** (vykresluje server, s přihlášením):
  stáhni vykreslené stránky do adresáře a statické soubory k nim zkopíruj
  z repozitáře (vzor `skills/test-ui-vpn-manager/scripts/rozdeleni.py`).
  Sleduje se i dynamický `import('…')` s doslovnou cestou.

**Čtečka obrazovky** (pravidla v `pristupnost.md`): po změně čehokoli,
co čtečka ohlašuje (přístupná jména, `aria-*`, dialogy, nabídky, živé
oblasti, hlášení formulářů, pořadí fokusu) spusť test se skutečnou
čtečkou GNOME Orca nad sestaveným webem:

```bash
bash skills/web-uprava/scripts/spust_ctecku.sh dist --scenar e2e/ctecka.json
```

- Běží v izolované relaci (vlastní D-Bus, AT-SPI, adresář soketů a headless
  gnome-shell), řeč jde do tichého sinku. Orcu, kterou uživatel používá,
  neovlivní a testy z více projektů nebo jazyků smí běžet souběžně.
- Jazyk určuje `lang` stránky (`en` anglicky, `cs` česky, …): platí pro
  hlášky Orcy i prohlížeč, ne jazyk plochy. Stránky v různých jazycích smí
  být v jednom scénáři, každý jazyk dostane vlastní Orcu. Vícejazyčné
  rozhraní se testuje v každém jazyce.
- Text každého prvku musí zaznít hlasem v jazyce jeho nejbližšího `lang`.
  Shodu `lang` se skutečným jazykem textu ověří jen nepovinné `jazyk`
  (u scénáře nebo stránky): stránka s jiným `lang` hned selže.
- Skončí-li Orca během testu, test hned selže s jejím kódem a výpisem
  (`Orca skončila s kódem …`); opakování ho nenahradí, hledej příčinu.
- Orca je z hlavní větve (`main`), sestavená do cache a aktualizovaná
  nejvýš jednou týdně, protože Orca z distribuce nese chyby, které main
  už opravil (Orca 50.3 občas neohlásí fokus v poli); systémovou spustí
  `--orca system`. Selže-li nový commit, test se
  sám zopakuje s posledním dobrým a rozliší chybu Orcy od chyby webu.
  Řádek `VAROVÁNÍ` ve výsledku ohlas uživateli. Postup a balíky pro
  sestavení: `knowledge/weby/ctecka-obrazovky-orca.md`, oddíl Orca z main.
- Scénář je JSON projektu (vzor `e2e/ctecka.json` v kovarstvikucera):
  nepovinně `jazyk` a `okno`, dále stránky (`adresa`, volitelně `cekej`
  a `odpovedi`:
  podstrčené odpovědi API, aby průchod formulářem nic neodeslal) s kroky.
  Akce kroku: `klavesa`, `fokus` (selektor), `klik` (selektor) nebo
  `psat` (text do pole s fokusem). Co má Orca říct, se bere ze stránky;
  `ocekavej` je položka nebo seznam: `"fokus"` (výchozí) je přístupné
  jméno prvku s fokusem podle prohlížeče, `"<selektor>"` text hlášení,
  chyby pole nebo živé oblasti, `{"rec": "<text>"}` doslovná řeč Orcy
  v jazyce stránky (změna stavu prvku, který fokus drží, např.
  `"rozbaleno"` po otevření nabídky: Orca jméno znovu neříká),
  `"nic"` jen přechod bez kontroly.
  `"viditelny": "<selektor>"` navíc viditelný text, který musí být ve
  jméně (např. titulek dialogu); `"cekej": "<selektor>"` u kroku počká,
  až se prvek zobrazí (potvrzení po odpovědi API).
- Krok projde jen tehdy, když Orca **v tomto kroku** vyslovila celý
  očekávaný text celými slovy, a viditelný text ovládacího prvku je
  v jeho přístupném jméně (SC 2.5.3). Text řečený jinde krok nesplní.
- Kroky musí být deterministické: akce, jejíž výsledek závisí na čase
  (animace, hra v reálném čase), do scénáře nepatří.
- Nový interaktivní prvek nebo hlášení přidej do scénáře v téže změně.
  Krok, který selže, oprav ve webu, ne ve scénáři. Diagnostika:
  `--log <soubor>` uloží ladicí log Orcy.
- **V testech projektu** jako `npm run check:ctecka` ve `verify`. Chybí-li
  v projektu, nahlas to a doplň ho.

**Jediné sestavení** (pravidla v `architektura-a-vykon.md`, Sestavení
a vydání): po změně `package.json`, `astro.config.*`, `robots.txt` nebo
odkazů v textech spusť nad sestaveným webem

```bash
python3 -I skills/web-uprava/scripts/kontrola_sestaveni.py dist
```

- Hlásí druhý příkaz sestavení, adresu webu mimo data, vydání, které nejde na
  ostrý web (`noindex`, `Disallow: /`), a odkaz nebo soubor vlastního webu
  zapsaný i s doménou.
- **V testech projektu** běží sama jako součást `check:pisma`.

**`llms.txt` a `llms-full.txt`** (pravidla v `ai-citelnost.md`): `llms.txt`
generuje projekt ze SSOT, `llms-full.txt` vzniká po buildu a před
kompresí ze sestaveného HTML. Kontrola patří do `verify` projektu:

```bash
# build, před kompresí
python3 -I skills/web-uprava/scripts/llms_full.py dist
# verify
python3 -I skills/web-uprava/scripts/kontrola_llms.py dist
```

- Kontrola hlídá formát obou souborů, odkazy na existující stránky ze
  sitemap, přístup robotů AI v `robots.txt` a `noai` ve stránkách.
  Hlavičku `X-Robots-Tag` a blokování v infrastruktuře neověří: to je
  NOT TESTED, dokud se nezkontroluje nasazený web.
- Převod HTML na Markdown je jen v `html_markdown.py`; v projektu se
  nepíše znovu.

**Externí odkazy v novém panelu** (pravidlo v `html-semantika.md`,
Interaktivní prvky): v šablonách ani v textech se `target` nepíše, nastaví
ho sestavení, po `llms_full.py` a před kompresí:

```bash
python3 -I skills/web-uprava/scripts/externi_odkazy.py dist
```

- Jen kontrola: volba `--kontrola`; ve `verify` ji dělá `check:zaklad`.
- Odkazy, které vytváří skript v prohlížeči, nevidí: tam `target`, `rel`
  a oznámení pro čtečky doplň ve skriptu.

**Sitemap a `<lastmod>`** (pravidla v `seo.md`, Procházení a indexace): po
změně generování sitemapy (`astro.config.*`, `_config.yml`, postbuild
skripty) nebo dat aktualizací (`updatedDate`, `modIso`, `dateModified`)
spusť nad sestaveným webem

```bash
python3 -I skills/web-uprava/scripts/kontrola_sitemapy.py dist
```

- Hlídá platný W3C Datetime (offset je při uvedení času povinný), datum
  ne v budoucnosti, hromadné časové razítko buildu/checkoutu, shodu
  `<lastmod>` s `dateModified` v JSON-LD a konzistenci `<sitemapindex>`.

**Obrázky (AVIF s náhradou WebP, `srcset`/`sizes`) a předkomprese** (pravidla
v `architektura-a-vykon.md` a `zakladni-pravidla.md`): po změně obrázků,
šablon s `<img>`/`<picture>` nebo `postbuild` skriptů spusť nad sestaveným
webem

```bash
python3 -I skills/web-uprava/scripts/kontrola_medii.py dist
```

- Hlídá, že každá bitmapa v `<img>` je v `<picture>` s AVIF jako prvním
  zdrojem a WebP jako náhradou a má `srcset` a `sizes`, že pozadí v CSS
  (soubory, `<style>`, `style="…"`) má AVIF i WebP v `image-set()` a že na
  webu není žádný soubor JPEG, PNG ani GIF kromě ikon webu v PNG
  (`rel="icon"`, `apple-touch-icon`, manifest).
- Hlídá, že AVIF i WebP mají v `srcset` stejné šířky, že je mezi nimi malá
  velikost pro mobil (nejvýš 480 px) a že každý odkazovaný soubor existuje.
- Porovná velikosti: AVIF, který není menší než WebP, je chyba (odeber ho).
  Obrázek jen s WebP projde s `data-bez-avif` (v CSS `--bez-avif: 1`);
  značku zapisuje sestavení po porovnání velikostí, ne člověk ručně.
- Hlídá, že každý komprimovatelný statický soubor (`html`, `css`, `js`, `svg`,
  `json`, `xml`, `txt`, `webmanifest`, `map`, `ttf`/`otf`/`eot`) má vedle
  sebe varianty `.zst`, `.br` i `.gz` (přeskakuje už komprimované formáty
  jako `woff2`, `avif`, `webp` a soubory, které komprese nezmenší).
- Rozbalí každou variantu a porovná ji s originálem; zastaralá, poškozená
  nebo osiřelá varianta je chyba (potřebuje `node`).
- Volby: `--jen-obrazky`, `--jen-komprese`.

**Obrázky po obnovení neprobliknou ani neposkočí** (pravidlo v
`architektura-a-vykon.md`, Obrázky a média): platí pro každý obrázek, i budoucí.
V šablonách se nic nepíše, doplní to sestavení po `llms_full.py` a před
kompresí:

```bash
# build
python3 -I skills/web-uprava/scripts/otisky_medii.py dist
# check:otisky
python3 -I skills/web-uprava/scripts/otisky_medii.py dist --kontrola
bash skills/web-uprava/scripts/spust_mezipamet.sh https://test.example.cz/
```

- První příkaz dá obrázkům v HTML otisk obsahu (`?v=…`) a stránkám s líným
  obrázkem skript `obrazky-hned`. Stálé adresy (sdílení, sitemapa, JSON-LD,
  přesměrování) nemění. Obrázky, jejichž adresu skládá skript v prohlížeči,
  nevidí: tu ber z atributu `data-*`.
- **V testech projektu** druhý příkaz jako `npm run check:otisky` ve `verify`
  a třetí v `scripts/nasadit.sh` po přepnutí testu (hlídá `check:zaklad`).
- Třetí příkaz ověří hlavičky na serveru a ve Firefoxu a Chromiu obnovuje
  stránky nahoře i uprostřed: viditelný obrázek nesmí chybět ani se pohnout. Jen
  s adresou webu si stránky vybere ze sitemapy. Místní server hlavičky nemá,
  proto jen nasazený web.
- Caddy (role `*_web` v linuxadm, vzor `galerie_web`): `immutable` pro
  `/_astro/*` a pro každý obrázek s neprázdným `v`, jinak `no-cache`.

**Texty pro lidi a pro AI** (pravidla v `zakladni-pravidla.md`, oddíl
Jazyk, a `ai-citelnost.md`): po změně obsahu stránek, SSOT s texty
(např. `stranky.yml`, `business.json`), `llms.txt` nebo popisů
a metadat zkontroluj **sestavený výstup** (stránky, `llms.txt`,
`llms-full.txt`, `title` a `description`), ne jen zdroj:

1. Pravopis a gramatika: překlepy, shoda podmětu s přísudkem, čárky
   (i ve spojkách „buď…, nebo“), pády („Vaši/Vaší“), mezery před
   interpunkcí a chybějící mezery za ní.
1. Typografie a místní formáty: pomlčky v rozsazích, data, časy, čísla,
   měna; žádné strojové zápisy ze SSOT pro JSON-LD v textu
   (`Mo-Fr 08:00-17:00`).
1. Úplnost vět: útržky bez podmětu (nadpis ztracený při migraci),
   zbytky navigace a výpisy kategorií, hlášky systému („Nenašli jsme
   nic…“), zdvojený text.
1. Fakta proti SSOT a mezi stránkami: roky, počty let, oblasti
   působnosti, kontakty, ceny. Rozpor neopravuj odhadem, nahlas ho.
1. Popisy v `llms.txt` a metadata: jedna věta, která odpovídá obsahu
   stránky.

**Křížová kontrola:** u změny textů ve více stránkách nebo celého SSOT
s texty zadej kontrolu nejméně dvěma **nezávislým** recenzentům
(subagentům), každému samostatně, bez tvých závěrů a bez výsledku
druhého. Dostanou cestu k výstupu, seznam bodů 1–5 a pokyn hlásit
nálezy s citací a návrhem opravy, nic neupravovat. Nálezy porovnej:
shodné oprav, sporné posuď proti pravidlům a nejisté předlož uživateli.
Ve zprávě uveď, kdo kontroloval a co našel.

**Šetrně s kontextem** (náklady rostou s velikostí kontextu krát počet
dotazů):

- Snímky obrazovky prohlížej jako náhledy:
  `python3 skills/web-uprava/scripts/nahledy.py <adresář se snímky>`
  (šířka 800 px, zhruba třetina tokenů celostránkového snímku). Plný
  snímek otevři jen při podezření, a to ve výřezu. Prohlížej jen snímky
  z rozměrů a režimů, kterých se změna týká.
- Recenzenty (subagenty) spouštěj jen u větších změn (nové rozhraní,
  nová funkce, změna rozvržení), ne u drobných oprav, a levnějším
  modelem, než je ten hlavní, pokud ho tvůj nástroj nabízí (v Claude
  Code parametr `model: sonnet` nástroje Agent; jiný nástroj podle své
  dokumentace, bez něj výchozí model).
- Testy do 10 minut pouštěj jedním příkazem v popředí a čti z výstupu
  jen souhrn (`tail`, `grep`); běh na pozadí s opakovaným čekáním stojí
  tah za tahem s celým kontextem.

## 5. Nahlas výsledek

Ke každé provedené kontrole uveď PASS / FAIL / NOT TESTED / NOT APPLICABLE
s nástrojem. Zvlášť vypiš chybějící fakta projektu, neověřené požadavky
a potřebné změny infrastruktury, které jsi neprovedl.
