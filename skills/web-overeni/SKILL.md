---
name: web-overeni
description: "Úplné akceptační ověření webu nebo webového rozhraní, spouští se jen na výslovný pokyn uživatele (před prvním vydáním, po velké architektonické změně a u změn formulářů, objednávek, plateb nebo přihlášení ho navrhni): build, validita HTML, axe (WCAG 2.2 AA), tři prohlížečová jádra, CSP a chyby konzole, Lighthouse, rozpočty, JSON-LD, odkazy, tajemství, požadavky na třetí strany a ruční přístupnost. Použij i před tvrzením, že je web připravený k vydání, když se uživatel ptá, zda web splňuje pravidla, standardy nebo podmínky („splňujeme vše?“; odpověď „nevím“ není přípustná, soulad se zjistí), a když spouštíš lighthouse nebo axe."
metadata:
  guard:
    commands:
      - "(?:^|[;&|(\\n]\\s*)(?:npx\\s+)?(?:\\S*/)?lighthouse\\s"
    requires:
      - "~/weby/knowledge/standardy/zakladni-pravidla.md"
      - "~/weby/knowledge/standardy/INDEX.md"
      - "~/weby/knowledge/standardy/overovani.md"
    revision:
      - file: "~/weby/knowledge/standardy/INDEX.md"
        pattern: 'Revize nejpozději: (\d{4}-\d{2}-\d{2})'
        message: "Postup úplné revize: skills/revize-standardu-webu/SKILL.md (v linuxadm). Lhůtu bez revize smí odložit jen uživatel."
      - file: "~/weby/knowledge/standardy/INDEX.md"
        pattern: 'Kontrola zdrojů nejpozději: (\d{4}-\d{2}-\d{2})'
        message: "Postup měsíční kontroly zdrojů: skills/revize-standardu-webu/SKILL.md, oddíl Měsíční kontrola zdrojů (v linuxadm). Lhůtu bez kontroly smí odložit jen uživatel."
---

# Úplné ověření webu

Pravidla, tabulka kontrol a význam výsledků jsou v
`~/weby/knowledge/standardy/overovani.md`. Skill je neopakuje.

## 1. Příprava

1. Načti `zakladni-pravidla.md`, `INDEX.md`, `overovani.md` a moduly, které
   odpovídají obsahu webu (tabulka v `INDEX.md`, řádek „Produkční vydání“).
2. Z faktů projektu vezmi příkazy, kanonický origin a CSP. Chybějící fakt
   nahlas; dotčená kontrola bude NOT TESTED.
3. Sestav **produkční** výstup. Testuje se sestavený výstup, ne zdroje.

## 2. Kontroly

Projdi všechny řádky tabulky „Úplný protokol“ v `overovani.md`. Použij
existující nástroje projektu; ekvivalentní nástroj zapiš do zprávy.

**Otázka „splňujeme pravidla?“ se zodpoví zjištěním, ne odhadem ani
„nevím“.** Kromě tabulky projdi každý požadavek MUSÍ / NESMÍ / MĚL BY
z načtených modulů, který žádný nástroj nehlídá (např. jednotky `px`
proti `rem`, breakpointy v `em`, design tokeny, `scroll-behavior`), a ověř
ho ve zdrojích a v sestaveném výstupu (`rg`, vypočtené styly
v prohlížeči). **„Chybí binárka v `$PATH`“ ani chybějící závislost
v `package.json` NENÍ přípustný důvod k `NOT TESTED`:** použij sdílené
spouštěče v `skills/web-uprava/scripts/`, které si nástroje samy připraví
do `~/.cache/web-kontroly/` nebo spustí přes Docker:

- HTML validace: `bash skills/web-uprava/scripts/spust_html.sh <dist|URL> [--pages "…"] [--headers-file <0600.json>]`
- Přístupnost (axe WCAG 2.2 AA): `bash skills/web-uprava/scripts/spust_axe.sh <dist|URL> [--pages "…"] [--headers-file <0600.json> | --storage-state <0600.json>]`
- Výkon (Lighthouse, mobilní profil, medián 3 běhů): `bash skills/web-uprava/scripts/spust_lighthouse.sh <dist|URL> [--pages "…"] [--headers-file <0600.json>]`
- Tajemství (Gitleaks v Dockeru): `bash skills/web-uprava/scripts/spust_gitleaks.sh [--dir|--git] <adresář>`
- Čtečka obrazovky (Orca): `bash skills/web-uprava/scripts/spust_ctecku.sh <dist|URL> --scenar <ctecka.json> [--headers-file <0600.json> | --storage-state <0600.json>]`

Pro aplikace s přihlášením (`vpn-manager`, `vouchers`) zapisuj hlavičky
(`Authorization`) nebo `storageState` jen do dočasného souboru s právy
`0600` a po běhu ho smaž (v `vpn-manageru` to dělá `ctecka.py`).
`NOT TESTED` zůstává jen to, co na tomto stroji ověřit nejde (skutečné
Safari, VoiceOver, NVDA, JAWS, TalkBack, terénní data), a ve zprávě
u něj stojí proč.
Výstupy logů a nástrojů, které mohou obsahovat tajemství, čti filtrované
podle pravidel projektu.

- Texty všech stránek, `llms.txt`, `llms-full.txt` a metadata zkontroluj
  podle skillu `web-uprava`, oddíl 4 („Texty pro lidi a pro AI“), vždy
  s křížovou kontrolou nezávislými recenzenty.
- Výkon měř opakovaně a uveď medián, profil a throttling.
- Ruční kontroly (klávesnice, 200 %, 320 px, rozestupy textu, čtečka
  obrazovky) proveď, nebo je nahlas jako NOT TESTED. Nikdy je
  neodhaduj.
- Čtečku obrazovky testuj scénářem projektu ve sdíleném nástroji
  `skills/web-uprava/scripts/spust_ctecku.sh` (skutečná Orca v izolované
  relaci, postup ve skillu `web-uprava`, oddíl 4, a
  `~/weby/knowledge/ctecka-obrazovky-orca.md`). Scénář musí projít všechny
  interaktivní prvky webu: odkazy na obsah, nabídky, dialogy, ohlášení
  živých oblastí a hlášení formulářů. PASS jen tehdy, když Orca v každém
  kroku vyslovila celý text, který stránka nabízí; výsledek platí jen pro
  Orcu v Chromiu.

## 3. Zpráva

Zprávu sestav podle oddílu „Zpráva“ v `overovani.md`: výsledek, nástroj
a naměřené hodnoty u každé kontroly, pak neodstraněná selhání, neověřené
požadavky, výjimky a zbývající ruční kontroly. Web je připravený k vydání
jen tehdy, když žádná povinná kontrola není FAIL a každé NOT TESTED
uživatel výslovně přijal; ani pak to neznamená shodu se standardem.
