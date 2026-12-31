---
name: pridani-aktuality
description: Postup tvorby nového příspěvku (článku) do _posts/ na webu RychloVláďa, včetně frontmatteru, zařazení obrázku a kontroly feedu.
metadata:
  guard:
    paths:
      - _posts/**
    verify:
      - paths:
          - _posts/**
        commands:
          - \bjekyll\s+build\b
        message: spusť bundle exec jekyll build a zkontroluj feed
---

# Přidání aktuality (článku)

Tento skill použij vždy, když se na webu RychloVláďa publikuje nová zpráva,
oznámení pro zákazníky, změna provozu nebo článek o službách.

______________________________________________________________________

## 1. Umístění a pojmenování souboru

Příspěvky leží ve složce `_posts/` a jejich název se řídí standardem Jekyllu:
`_posts/YYYY-MM-DD-nazev-prispevku.html` (nebo `.md`)

Příklad: `_posts/2026-09-08-zmena-provozni-doby.html`

______________________________________________________________________

## 2. Povinný Frontmatter

Na začátku souboru musí být YAML hlavička:

```yaml
---
layout: post
title: "📣 Upozornění zákazníkům 📣 — Název článku"
subtitle: "Výstižný podtitulek článku"
date: YYYY-MM-DD
background: '/img/posts/YYYY-MM-DD.webp'
keywords: 'rychlovláďa, opravna obuvi, klíče, otevírací doba'
sitemap: true
---
```

### Pravidla pro obrázek (`background`)

- Obrázky ukládej do `img/posts/`.
- Originál ulož jako WebP široký aspoň 1792 px a spusť
  `python3 scripts/obrazky.py`: vyrobí všechny velikosti v AVIF a WebP
  (`img/opt/`, `_data/obrazky.json`), commitují se.
- V těle článku uveď obrázek v tagu `<figure>` s popiskem `<figcaption>`
  a smysluplným `alt` textem, vždy přes include:

  ```html
  {% include obrazek.html src="/img/posts/YYYY-MM-DD.webp" alt="Popis" %}
  ```

### Pravidla pro emotikon `📣` v titulku

- Emotikon `📣` v titulku (`title: "📣 Upozornění zákazníkům..."`) se používá
  **výhradně u nejnovější (aktuální) zprávy**.
- Při vydání nové zprávy s `📣` je nutné z předchozího článku `📣` z titulku
  odstranit, aby v seznamu aktualit nebyl symbol duplicitní.

______________________________________________________________________

## 3. Tělo příspěvku a povinné includy

Text piš srozumitelně v češtině. Na konec každého příspěvku vlož:

```html
{% include h-card.html %}

{% include working_day.html %}
```

Tím zajistíš, že čtenář článku i vyhledávač uvidí aktuální kontakt i otevírací
dobu.

______________________________________________________________________

## 4. Ověření

1. Spusť lokální build:

   ```bash
   bundle exec jekyll build
   ```

1. Zkontroluj výstupy:

   Nový článek v `_site/YYYY/MM/DD/nazev-prispevku.html`.

   Záznam v seznamu článků `_site/posts/index.html`.

   Přítomnost nového článku v `_site/feed.xml` a `_site/sitemap.xml`.
