---
name: web-migrace
description: "Migrace webu do Astra (z WordPressu, Bloggeru, Jekyllu nebo jiného CMS) a převzetí webu, který migroval jiný agent. Použij, když se má web přepsat na statický, nahradit WordPress, zkontrolovat hotová migrace, nebo před prvním vydáním migrovaného webu. Hlídá staré adresy včetně obrázků z wp-content, vyřazené články, mrtvé odkazy a chyby exportu."
metadata:
  guard:
    paths:
      - "**/wp_expected_urls.json"
      - "~/weby/*/src/data/wp_expected_urls.json"
    verify:
      - paths:
          - "**/wp_expected_urls.json"
          - "~/weby/*/src/data/wp_expected_urls.json"
        commands: ['kontrola_zakladu\.py', 'check:zaklad']
        message: "spusť skills/web-zalozeni/scripts/kontrola_zakladu.py <projekt> --migrace"
---

# Migrace webu do Astra

Migrace je založení webu a převod starého obsahu. Nejdřív proto platí celý
skill `web-zalozeni`, hlavně oddíl „Na co se zapomíná“ (měření, zásady,
značka, oznámení vyhledávačům). Tady je jen to, co přidává starý web.

## 1. Před začátkem se zeptej

- Co ze starého obsahu se smí vyřadit a co se nesmí měnit.
- Co se starými funkcemi (komentáře, formuláře, obchod, dary).

## 2. Staré adresy

1. Sbírej je ze sitemapy, databáze, Search Console **i z
   `wp-content/uploads`**, včetně zmenšenin (`-300x222`). Na obrázky vedou
   odkazy z vyhledávačů a cizích webů.
1. Všechny patří do `src/data/wp_expected_urls.json`; přesměrování na
   nejbližší stránku nebo soubor do `redirects.json`.
1. Vyřazená adresa vrací 404 a patří do `wp_odebrane_urls.json`. Na úvodní
   stránku se nepřesměrovává.

## 3. Obsah

1. Odkazy v článcích strojově ověř. Upoutávku, jejíž cíl zanikl, navrhni
   uživateli k vyřazení, sám ji neodebírej.
1. Obsah a texty rozhraní převáděj rovnou do dat jazyka
   (`src/data/<jazyk>/`), ne do šablon, a věty rozdělené v CMS na kousky
   slož zpět do celých (skill `web-uprava`, oddíl 4, `check:texty` s `--vse`).
   Články z CMS jsou obsah jazyka, i s HTML: nech je ve vlastních souborech,
   mimo společné údaje. Znění textů se převodem nemění.
1. U převzatého webu, který migroval jiný agent, spusť totéž a nalezené
   texty v šablonách přesuň před prvním vydáním.
1. V sestaveném webu nesmí zůstat titulky uříznuté na „…“, odkazy
   `file://` ani strojové popisky chybějících obrázků.
1. Zásady ochrany údajů z WordPressu nepřebírej. Popisují komentáře,
   Gravatar a cookies, které statický web nemá.
1. Barvy, písma (včetně licencí), loga, ikony a sdílecí obrázek ze starého
   webu převezmi a popiš do `brand/` podle standardu `znacka.md`
   (`brand-guidelines.md`, `tokens.json`, `logo/`, `fonts/`) a hlídej shodu
   s CSS a kontrasty automatickým testem. Roztroušené hodnoty ze starého
   motivu CMS v projektu nenechávej.

1. Převzaté obrázky mají stálé názvy bez otisku. Trvalou mezipaměť jim podle
   adresáře nedávej; otisk do adres na stránkách doplní sestavení
   (`otisky_medii.py`, skill `web-uprava`, oddíl 4) a staré adresy zůstanou.

## 4. Kontrola

```bash
python3 -I skills/web-zalozeni/scripts/kontrola_zakladu.py . --migrace
```

Do `verify` patří i `check:parita` (každá stará adresa má stránku,
přesměrování, nebo záznam o vyřazení). Po nasazení testu ověř vzorek starých
adres i obrázků přímo na testovací doméně: přesměrování dělá server.
