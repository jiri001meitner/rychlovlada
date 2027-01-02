---
name: web-zalozeni
description: "Založení nového webu, webové aplikace nebo webového rozhraní (administrace, Admin UI, rozhraní role v linuxadm), i doplnění webového rozhraní do existujícího projektu. Použij před `npm create`, `npm init`, `create-astro`, `jekyll new` i před ručním založením první stránky nebo šablony. Zavede fakta projektu, jediný zdroj pravdy (SSOT), detekci zástupných údajů a ověřovací nástroje podle závazných standardů pro weby."
metadata:
  guard:
    commands:
      - "(?:^|[;&|(\\n]\\s*)(?:npm|pnpm|yarn)\\s+(?:create|init)\\b"
      - "(?:^|[;&|(\\n]\\s*)npx\\s+create-astro\\b"
      - "(?:^|[;&|(\\n]\\s*)(?:bundle\\s+exec\\s+)?jekyll\\s+new\\b"
    requires:
      - "~/weby/knowledge/standardy/zakladni-pravidla.md"
      - "~/weby/knowledge/standardy/INDEX.md"
      - "~/weby/knowledge/standardy/fakta-projektu-sablona.md"
    revision:
      - file: "~/weby/knowledge/standardy/INDEX.md"
        pattern: 'Revize nejpozději: (\d{4}-\d{2}-\d{2})'
        message: "Postup úplné revize: skills/revize-standardu-webu/SKILL.md (v linuxadm). Lhůtu bez revize smí odložit jen uživatel."
      - file: "~/weby/knowledge/standardy/INDEX.md"
        pattern: 'Kontrola zdrojů nejpozději: (\d{4}-\d{2}-\d{2})'
        message: "Postup měsíční kontroly zdrojů: skills/revize-standardu-webu/SKILL.md, oddíl Měsíční kontrola zdrojů (v linuxadm). Lhůtu bez kontroly smí odložit jen uživatel."
---

# Založení webu nebo webového rozhraní

Normativní pravidla jsou v `~/weby/knowledge/standardy/`. Skill je
neopakuje. Zakládá-li se zároveň repozitář, postupuj nejdřív podle skillu
`zakladani-repozitare` a tento skill použij pro webovou část.

## 1. Načti pravidla

Načti `zakladni-pravidla.md`, `INDEX.md` a podle položky „Nový web nebo nové
webové rozhraní“ všechny relevantní moduly. U prodeje spotřebitelům
(objednávky, platby, vouchery) i oddíl o prodeji na dálku
v `soukromi-a-pravo-cz.md`.

## 2. Fakta projektu

1. Do `AGENTS.md` (u rozhraní role v linuxadm do README role a odkaz do
   `AGENTS.md`) vlož sekci „Fakta projektu“ podle
   `fakta-projektu-sablona.md`.
1. Vyplň, co víš jistě. Ostatní označ `UNKNOWN` a seznam předlož
   uživateli. Kanonický origin, jazyk, správu infrastruktury a SSOT
   potřebuješ před první stránkou; CSP před prvním skriptem nebo stylem.
1. Do `AGENTS.md` přidej i odkaz na standardy:
   „Pro web platí závazné standardy `~/weby/knowledge/standardy/`; změny
   webu se dělají podle skillu `web-uprava`.“

## 3. Architektura

- Zvol nejjednodušší architekturu, která splní zadání (vykreslování a JS
  podle `architektura-a-vykon.md`). Volbu frameworku a závislostí předlož
  uživateli s důvodem.
- Zaveď SSOT pro obchodní údaje a generuj z něj navigaci, metadata,
  strukturovaná data a případné `llms.txt`.
- **Texty připrav pro překlad hned**, i když web začíná v jednom jazyce
  (`vicejazycnost.md`):
  společné údaje v `src/data/`, texty v `src/data/<jazyk>/` pod stejnými
  klíči, spojuje je jediný modul v `src/lib/`, šablony a skripty texty
  neobsahují. Vzor je `mordecAI` (`src/data/jazyky.ts`, `src/data/types.ts`),
  pro prvek uvnitř věty `galerie.meitner.cz` (`src/components/Vzor.astro`).
  Na výchozí jazyk se zeptej uživatele. Dodatečný převod je mnohem dražší.
- Zaveď detekci nevyřešených zástupných údajů při produkčním buildu
  (validace povinných polí SSOT; značky zástupného textu zapiš do faktů
  projektu). Pravidla detekce jsou v `overovani.md`.

## 4. Ověřovací nástroje

Připrav nástroje pro úplný protokol z `overovani.md` jen v rozsahu, který
projekt potřebuje, a příkazy zapiš do faktů projektu. Nepřidávej
závislosti, které by duplikovaly existující nástroje.

Od první stránky zařaď do `verify` a CI `check:texty` v plném režimu
(skill `web-uprava`, oddíl 4):
`bash skills/web-uprava/scripts/texty/spust_texty.sh . --vse`.

Každý web má vlastní písma ze souborů, které sám posílá. Zařaď
`check:pisma` (skill `web-uprava`, oddíl 4) do `verify` i do
`scripts/nasadit.sh` a určená písma zapiš do faktů projektu. Do testů
patří i `kontrola_puvodu.py` (žádné externí CDN; vlastní CDN a schválené
služby jen z faktů projektu).

## 5. Na co se zapomíná

Platí pro nový web i pro migraci. Vzniklo z webů, kterým tyto věci
chyběly, přestože jejich testy prošly.

1. **Měření:** zeptej se, zda se má návštěvnost měřit v Matomu. Naše weby
   se měří; „neměří se“ smí být ve faktech jen s poznámkou, že tak rozhodl
   uživatel. Měření obnáší: web v Matomu a doménu v `matomo_cors` (na
   xerxes jen se souhlasem, `knowledge/matomo-cors-tracker-vs-sprava.md`
   v linuxadm), kód bez cookies měřící jen na ostré doméně (vzor
   `jiri.meitner.cz/src/client/analytics.ts`), adresu měření v CSP role
   (`script-src`, `connect-src`, `img-src`) a zásady, které ho popisují.
   Ověř v prohlížeči s touto CSP a zachyceným odesláním.
1. **Zásady ochrany údajů** piš podle skutečného provozu (logy, Matomo,
   IP adresy), ne ze šablony. Na správce údajů a kontakt se zeptej.
1. **Značka:** chybí-li `brand/`, vytvoř ji podle standardu `znacka.md`
   (povinné jádro: `brand-guidelines.md`, `tokens.json`, `logo/`, `fonts/`
   včetně licencí písem) a přidej automatický test shody s CSS a kontrastů
   WCAG 2.2 AA. Úplnost `brand/` hlídá `check:zaklad`
   (`kontrola_zakladu.py` / `kontrola_znacky.py`).
1. **Písmo** měj v jednom souboru. Rozdělené na základní a české znaky se
   na pomalé lince načte zčásti a písma se smíchají uvnitř slova.
1. **Oznámení vyhledávačům** spouští `scripts/vydat.sh` sám po přepnutí
   ostrého webu (vzor `centruminvestic.cz`). Ruční krok se zapomene.
1. **Stálé záhlaví:** `html { scrollbar-gutter: stable }` a stejná šířka
   záhlaví na všech stránkách. Kontrola je povinná ve `verify`
   (běží v `check:pisma`).
1. **Mezi stránkami nesmí probliknout prázdné pozadí:** do společných stylů
   dej `@view-transition` podle `architektura-a-vykon.md` (Podpora
   prohlížečů a CSS). Kontrola je povinná (běží v `check:pisma`).
1. **Jediné sestavení:** jen `npm run build`, adresa webu jen v datech, test
   i ostrý web dostanou totéž vydání (`architektura-a-vykon.md`, Sestavení
   a vydání). Kontrola je povinná (běží v `check:pisma`).
1. **Obrázky po obnovení stránky nesmí probliknout:** `otisky_medii.py`
   v `build`, `check:otisky` ve `verify`, `spust_mezipamet.sh` po přepnutí
   testu v `scripts/nasadit.sh` a trvalá mezipaměť adres s otiskem v roli
   Caddy (skill `web-uprava`, oddíl 4).
1. **Kontrola** patří do `verify` jako `check:zaklad`, po buildu:

```bash
python3 -I skills/web-zalozeni/scripts/kontrola_zakladu.py .
```

Kontrola hlídá, co jde zjistit strojově. Nález oprav v projektu, kontrolu
neoslabuj.

## 6. Test a první vydání

1. **Test nasazuj sám, bez ptaní,** po každé změně, kterou má uživatel
   vidět (commit, push, `scripts/nasadit.sh`). Bez nasazení změnu nevidí.
1. **Web se sestavuje jednou.** `nasadit.sh` sestaví vydání z pushnutého
   commitu, nahraje ho a přepne na něj `test`. `scripts/vydat.sh` nic
   nesestavuje, jen atomicky přepne `prod` na totéž vydání: na ostrý web
   jde přesně to, co uživatel viděl na testu.
1. **Test je vždy za ipinfo:** web vidí jen klienti VPN
   (`vpn_clients_vs_external`, `handle @localClients`), všichni ostatní na
   každé adrese dostanou `import ipinfo`. Ověřuje to `overit_ochranu_testu`
   při každém nasazení. Xerxes ani tvůj počítač nejsou „zvenku“, jsou na
   seznamu povolených.
1. Díky tomu test nepotřebuje `noindex`, proužek
   „testovací verze“ ani jiné odlišnosti. Matomo se samo spustí jen na
   ostré doméně (vzor `jiri.meitner.cz`).
1. **Ostrý web jen na pokyn uživatele.**
1. Po nasazení testu otevři změněné stránky přímo na testovací doméně,
   místní výsledek není nasazený výsledek.

Proveď úplný protokol podle skillu `web-overeni`.
