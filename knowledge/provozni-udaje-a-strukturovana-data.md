# Provozní údaje a strukturovaná data (Schema.org a h-card) — rychlovlada

Zapsáno 2026-09-08. Čti vždy, než začneš hledat nebo upravovat kontakty, adresu,
otevírací dobu, dovolenou nebo strukturovaná data pro vyhledávače.

______________________________________________________________________

## 1. Rozdělení zdrojů pravdy pro provozní údaje

Na tomto webu jsou provozní údaje rozděleny na dvě místa podle toho, zda jsou
statické, nebo se mění a obsahují strukturované HTML značkování:

- IČO, Vedoucí
  - Kde je definován: `_config.yml` (`ICO`, `vedouci`, `vedouci_*`)
  - Jak se propsává na web: Přes proměnné Liquid šablony `{{ site.ICO }}` apod.
- Adresa a lokalita
  - Kde je definován: `_config.yml` (`streetAddress`, `postalCode`,
    `addressLocality`)
  - Jak se propsává na web: `_includes/h-card.html`
    a `_includes/working_day.html`
- Telefon
  - Kde je definován: `_config.yml` (`telephone`, `telephone_long`)
  - Jak se propsává na web: `_includes/h-card.html`
    a `_includes/working_day.html`
- GPS souřadnice a mapy
  - Kde je definován: `_config.yml` (`latitude`, `longtitude`, `google_maps`,
    `mapy_cz`)
  - Jak se propsává na web: `_includes/h-card.html`
- E-mail
  - Kde je definován: `_includes/h-card.html` (JavaScript obfuskace)
  - Jak se propsává na web: Klikací odkaz s ochranou proti robotům
- **Otevírací doba**
  - Kde je definován: **`_includes/working_day.html`**
  - Jak se propsává na web: Vkládá se do stránek (`index`, `about`, `contact`,
    `sluzby`) i článků
- **Dovolená a odstávky**
  - Kde je definován: **`_includes/dovolena.html`**
  - Jak se propsává na web: Inkludována uvnitř `_includes/working_day.html`
- Seznam služeb
  - Kde je definován: `_includes/h-card.html` a `sluzby.html`
  - Jak se propsává na web: HTML seznam s `itemprop="makesOffer"`

______________________________________________________________________

## 2. Strukturovaná data pro vyhledávače (Schema.org)

Web používá mikrodátové značení Schema.org pro zobrazení bohatých výňatků (Rich
Snippets) ve vyhledávačích Google a Seznam.

### Pravidelná otevírací doba

V `_includes/working_day.html` je element:

```html
<div itemprop="openingHours" content="Mo 08:00-18:00, … Fr 08:00-14:00">
```

Celá hodnota `content` (v souboru na jednom řádku): `Mo 08:00-18:00,
Tu 08:00-18:00, We 08:00-18:00, Th 08:00-18:00, Fr 08:00-14:00`.

- **Pozor na desynchronizaci:** Nestačí upravit český text pro návštěvníky.
  Pokud neupravíš atribut `content`, vyhledávače budou návštěvníkům ve
  výsledcích hledání zobrazovat starou otevírací dobu.
- Formát: anglické zkratky dnů (`Mo`, `Tu`, `We`, `Th`, `Fr`, `Sa`, `Su`) a časy
  `HH:MM-HH:MM`. Dny, kdy je zavřeno, se neuvádějí.

### Dočasná dovolená

V `_includes/dovolena.html` se využívá typ `specialOpeningHoursSpecification`:

- `validFrom` a `validThrough` musí být v ISO formátu `YYYY-MM-DD`.
- Dny v týdnu odkazují na URI: `https://schema.org/Monday` atd.
- `opens` a `closes` jsou nastaveny na `"Closed"`.
- Mimo období dovolené je celý blok zakomentovaný v HTML komentáři
  `<!-- ... -->`.

### Vizitka podniku (`LocalBusiness` a `h-card`)

V `_includes/h-card.html` je kombinace sémantických mikroformátů `h-card` (třídy
`p-name`, `p-adr`, `p-tel`) a Schema.org
`itemscope itemtype="https://schema.org/LocalBusiness"`. E-mail není uložen
v čistém textu v `_config.yml`, ale skládá se JavaScriptem při kliknutí
v `_includes/h-card.html` (`marcela.olb[zavinac]seznam.cz`), aby byl chráněn
před web scrapers. `LocalBusiness` obsahuje vazby `hasMap` a `sameAs` odkazující
na ověřený Google Firemní profil, Mapy.com, profil na Firmy.cz a Facebook.

### Recenze a hodnocení podniku

Na webu se nepoužívá statický blok `aggregateRating` v HTML. Google od roku 2019
zakazuje *self-serving reviews* pro `LocalBusiness` a hodnocení si vyhledávač
páruje přímo z propojeného profilu na Google Mapách (kde je skutečné hodnocení
zákazníků).
