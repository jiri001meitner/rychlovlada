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
        commands: ['kontrola_pisem\.py', '\bpisma\.py\b']
        message: "spusť kontrolu písem v obou variantách (skill web-uprava, oddíl 4: kontrola_pisem.py, u vpn-manageru pisma.py)"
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
        commands: ['kontrola_puvodu\.py', '\bpuvod\.py\b']
        message: "spusť kontrolu původu zdrojů (skill web-uprava, oddíl 4: kontrola_puvodu.py, u vpn-manageru puvod.py)"
      - paths:
          - "**/llms.txt.ts"
          - "**/llms.txt"
          - "**/robots.txt.ts"
          - "**/robots.txt"
          - "**/scripts/postbuild.*"
        commands: ['kontrola_llms\.py']
        message: "spusť kontrolu llms.txt, llms-full.txt a robots.txt nad sestaveným webem (skill web-uprava, oddíl 4: kontrola_llms.py)"
      - paths:
          - {glob: "**/*.html", contains: "aria-live|aria-modal|aria-label|<dialog\\b|role=\"(dialog|alertdialog|alert|status|menu|tab|tablist)\""}
          - {glob: "**/*.html.j2", contains: "aria-live|aria-modal|aria-label|<dialog\\b|role=\"(dialog|alertdialog|alert|status|menu|tab|tablist)\""}
          - {glob: "**/*.astro", contains: "aria-live|aria-modal|aria-label|<dialog\\b|role=\"(dialog|alertdialog|alert|status|menu|tab|tablist)\""}
          - {glob: "**/*.jsx", contains: "aria-live|aria-modal|aria-label|<dialog\\b|role=\"(dialog|alertdialog|alert|status|menu|tab|tablist)\""}
          - {glob: "**/*.tsx", contains: "aria-live|aria-modal|aria-label|<dialog\\b|role=\"(dialog|alertdialog|alert|status|menu|tab|tablist)\""}
          - {glob: "**/*.vue", contains: "aria-live|aria-modal|aria-label|<dialog\\b|role=\"(dialog|alertdialog|alert|status|menu|tab|tablist)\""}
          - {glob: "**/*.svelte", contains: "aria-live|aria-modal|aria-label|<dialog\\b|role=\"(dialog|alertdialog|alert|status|menu|tab|tablist)\""}
          - "**/ctecka.json"
        commands: ['kontrola_ctecky\.py', 'spust_ctecku\.sh', 'check:ctecka']
        message: "spusť test se čtečkou obrazovky (skill web-uprava, oddíl 4: spust_ctecku.sh se scénářem projektu, npm run check:ctecka)"
---

# Úprava webu nebo webového rozhraní

Normativní pravidla jsou v `~/weby/knowledge/standardy/` (v linuxadm
`knowledge/weby/standardy/`). Tento skill je **neopakuje**, jen říká, jak
s nimi pracovat. Při rozporu platí standardy; mají-li projektová pravidla
v `AGENTS.md` přísnější požadavek, platí ten.

## 1. Načti pravidla

1. `zakladni-pravidla.md` a `INDEX.md` (strážce bez nich změnu nepustí).
2. Podle tabulky „Co načíst podle úlohy“ v `INDEX.md` načti moduly, kterých
   se změna týká. Spadá-li do více řádků, načti moduly ze všech.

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
- Obchodní údaje ber jen ze SSOT. Chybějící údaj nahlas, nevymýšlej ho.
- Infrastrukturu (Caddy, hlavičky, přesměrování) měň jen tam, kde to
  dovolují fakta projektu a hranice infrastruktury.

## 4. Ověř přiměřeně

Spusť kontroly, které se týkají změny (oddíl „Přiměřenost“ v
`overovani.md`), existujícími nástroji projektu. Má-li projekt vlastní
ověřovací skill (např. `test-ui-vpn-manager`, `verify-admin-ui`), postupuj
podle něj. Úplný protokol (skill `web-overeni`) je povinný před prvním
vydáním, po velké architektonické změně a u kritických procesů.

**Písma** (pravidla v `architektura-a-vykon.md`, oddíl Fonty): po změně
CSS, souborů písem nebo `font-family` spusť kontrolu obou variant, určená
písma jdou z původu webu (žádná služba třetí strany), načtou se a vykreslují,
a náhradní písmo nerozbije vzhled:

```bash
python3 -m venv /tmp/pwvenv && /tmp/pwvenv/bin/pip install -q playwright   # jednou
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
- **Původ zdrojů** (`bezpecnost.md`): po přidání externího odkazu
  (`src`/`href` na `https://…`, `@import`) a před vydáním spusť
  `kontrola_puvodu.py URL … [--allow-origin <vlastní CDN>] [--allow-service
  <schválená služba>]`. Obě volby ber jen z faktů projektu; službu, která
  tam není (např. reCAPTCHA), nepřidávej do příkazu, ale nahlas uživateli.
- **V testech projektu** obě kontroly spouští `spust_kontroly.sh` nad
  sestaveným webem (vlastní HTTP server, venv s Playwrightem podle
  `scripts/requirements.txt` v `~/.cache/web-kontroly`):
  `bash skills/web-uprava/scripts/spust_kontroly.sh dist --expect "…"
  --pages "/ /cs/"` jako `npm run check:pisma` v `verify`. Určená písma,
  vlastní CDN a schválené služby ber z faktů projektu. Chybí-li krok
  v testech projektu, nahlas to a doplň ho.
- **Aplikace s přihlášením** (bez sestaveného webu): místo adresáře předej
  adresu běžící aplikace a přihlášenou relaci `--storage-state <soubor>`
  (Playwright `storageState` z e2e testu projektu, soubor 0600, po testu
  smazat; vzor `~/docker/vouchers/skills/verify-admin-ui/examples/pisma-e2e.cjs`).

**Čtečka obrazovky** (pravidla v `pristupnost.md`): po změně čehokoli,
co čtečka ohlašuje (přístupná jména, `aria-*`, dialogy, nabídky, živé
oblasti, hlášení formulářů, pořadí fokusu) spusť test se skutečnou
čtečkou GNOME Orca nad sestaveným webem:

```bash
bash skills/web-uprava/scripts/spust_ctecku.sh dist --scenar e2e/ctecka.json
```

- Běží v izolované relaci (vlastní D-Bus, AT-SPI a headless gnome-shell),
  řeč jde do tichého sinku. Orcu, kterou uživatel používá, neovlivní.
- Scénář je JSON projektu (vzor `e2e/ctecka.json` v kovarstvikucera):
  `jazyk`, `okno` a stránky (`adresa`, volitelně `cekej` a `odpovedi`:
  podstrčené odpovědi API, aby průchod formulářem nic neodeslal) s kroky.
  Akce kroku: `klavesa`, `fokus` (selektor), `klik` (selektor) nebo
  `psat` (text do pole s fokusem). Co má Orca říct, se bere ze stránky;
  `ocekavej` je položka nebo seznam: `"fokus"` (výchozí) je přístupné
  jméno prvku s fokusem podle prohlížeče, `"<selektor>"` text hlášení,
  chyby pole nebo živé oblasti, `"nic"` jen přechod bez kontroly.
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

**`llms.txt` a `llms-full.txt`** (pravidla v `ai-citelnost.md`): `llms.txt`
generuje projekt ze SSOT, `llms-full.txt` vzniká po buildu a před
kompresí ze sestaveného HTML. Kontrola patří do `verify` projektu:

```bash
python3 -I skills/web-uprava/scripts/llms_full.py dist      # build, před kompresí
python3 -I skills/web-uprava/scripts/kontrola_llms.py dist  # verify (staging build: --staging)
```

- Spouštěj nad produkčním buildem (kanonický origin v odkazech).
- Kontrola hlídá formát obou souborů, odkazy na existující stránky ze
  sitemap, přístup robotů AI v `robots.txt` a `noai` ve stránkách.
  Hlavičku `X-Robots-Tag` a blokování v infrastruktuře neověří: to je
  NOT TESTED, dokud se nezkontroluje nasazený web.
- Převod HTML na Markdown je jen v `html_markdown.py`; v projektu se
  nepíše znovu.

**Texty pro lidi a pro AI** (pravidla v `zakladni-pravidla.md`, oddíl
Jazyk, a `ai-citelnost.md`): po změně obsahu stránek, SSOT s texty
(např. `stranky.yml`, `business.json`), `llms.txt` nebo popisů
a metadat zkontroluj **sestavený výstup** (stránky, `llms.txt`,
`llms-full.txt`, `title` a `description`), ne jen zdroj:

1. Pravopis a gramatika: překlepy, shoda podmětu s přísudkem, čárky
   (i ve spojkách „buď…, nebo“), pády („Vaši/Vaší“), mezery před
   interpunkcí a chybějící mezery za ní.
2. Typografie a místní formáty: pomlčky v rozsazích, data, časy, čísla,
   měna; žádné strojové zápisy ze SSOT pro JSON-LD v textu
   (`Mo-Fr 08:00-17:00`).
3. Úplnost vět: útržky bez podmětu (nadpis ztracený při migraci),
   zbytky navigace a výpisy kategorií, hlášky systému („Nenašli jsme
   nic…“), zdvojený text.
4. Fakta proti SSOT a mezi stránkami: roky, počty let, oblasti
   působnosti, kontakty, ceny. Rozpor neopravuj odhadem, nahlas ho.
5. Popisy v `llms.txt` a metadata: jedna věta, která odpovídá obsahu
   stránky.

**Křížová kontrola:** u změny textů ve více stránkách nebo celého SSOT
s texty zadej kontrolu nejméně dvěma **nezávislým** recenzentům
(subagentům), každému samostatně, bez tvých závěrů a bez výsledku
druhého. Dostanou cestu k výstupu, seznam bodů 1–5 a pokyn hlásit
nálezy s citací a návrhem opravy, nic neupravovat. Nálezy porovnej:
shodné oprav, sporné posuď proti pravidlům a nejisté předlož uživateli.
Ve zprávě uveď, kdo kontroloval a co našel.

## 5. Nahlas výsledek

Ke každé provedené kontrole uveď PASS / FAIL / NOT TESTED / NOT APPLICABLE
s nástrojem. Zvlášť vypiš chybějící fakta projektu, neověřené požadavky
a potřebné změny infrastruktury, které jsi neprovedl.
