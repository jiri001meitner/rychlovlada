---
name: aktualizace-frontend-knihoven
description: Postup aktualizace vendorovaných knihoven (Bootstrap SCSS i JS, Clean Blog, Font Awesome) v assets/vendor/.
metadata:
  guard:
    paths:
      - assets/vendor/**
      - package.json
      - package-lock.json
      - _includes/scripts.html
      - _includes/head.html
    verify:
      - paths:
          - assets/vendor/**
          - _includes/scripts.html
          - _includes/head.html
        commands:
          - \bjekyll\s+build\b
        message: spusť bundle exec jekyll build
---

# Aktualizace frontendových knihoven

Tento skill použij vždy, když se aktualizují závislosti Bootstrapu, šablony
Clean Blog nebo ikon Font Awesome.

______________________________________________________________________

## 1. Architektura knihoven

Web **nepoužívá `node_modules` za běhu** a z cizích serverů (CDN) nenačítá nic.
Všechny knihovny jsou **vendorované v `assets/vendor/`**:

- Bootstrap SCSS a šablona Clean Blog se kompilují do `assets/main.css` přes
  `_sass/styles.scss`.
- Bootstrap JS odkazuje `_includes/scripts.html`.
- Font Awesome (hotové CSS a písma ikon) odkazuje `_includes/head.html`.

`package.json` uvádí balíčky pouze jako **záznam verzí**, nic se z něj za běhu
nesestavuje. Pouhé `npm update` nestačí.

______________________________________________________________________

## 2. Postup aktualizace krok za krokem

### Krok 1: Stažení nové verze přes npm

```bash
npm install <balíček>@<verze>
```

To aktualizuje `package.json`, `package-lock.json` a stáhne soubory do
`node_modules/`.

### Krok 2: Kopírování do `assets/vendor/`

- Bootstrap SCSS:

  ```bash
  rm -rf assets/vendor/bootstrap/scss
  cp -r node_modules/bootstrap/scss assets/vendor/bootstrap/
  ```

- Bootstrap JS:

  ```bash
  cp node_modules/bootstrap/dist/js/bootstrap.bundle.min.js \
    assets/vendor/bootstrap/js/
  cp node_modules/bootstrap/LICENSE assets/vendor/bootstrap/
  ```

- Clean Blog SCSS a JS:

  ```bash
  cp node_modules/startbootstrap-clean-blog/src/scss/styles.scss \
    assets/vendor/startbootstrap-clean-blog/scss/
  cp node_modules/startbootstrap-clean-blog/src/scss/_variables.scss \
    assets/vendor/startbootstrap-clean-blog/scss/
  cp node_modules/startbootstrap-clean-blog/src/js/scripts.js \
    assets/vendor/startbootstrap-clean-blog/js/
  ```

- Font Awesome (CSS a písma ikon):

  ```bash
  FA=node_modules/@fortawesome/fontawesome-free
  cp "$FA/css/all.min.css" assets/vendor/fontawesome/css/
  cp "$FA"/webfonts/*.woff2 assets/vendor/fontawesome/webfonts/
  cp "$FA/LICENSE.txt" assets/vendor/fontawesome/
  ```

### Krok 3: Oprava importu v Clean Blog SCSS

V souboru `assets/vendor/startbootstrap-clean-blog/scss/styles.scss` musí import
Bootstrapu směřovat na relativní cestu:

```scss
@import "../../bootstrap/scss/bootstrap";
```

(Původní upstreamový import míří do `node_modules`, což Jekyll v `_sass`
nenajde).

Ve `scss/variables/_typography.scss` musí za `"Lora"` následovat
`"Lora nahradni"` a za `"Open Sans"` `"Open Sans nahradni"` (náhrady
s metrikami písem webu, `_sass/_fonts.scss`). Odkazy na Google Fonts ze
šablony se nepřebírají.

______________________________________________________________________

## 3. Kontrola a ověření

1. **Sestavení**:

   ```bash
   bundle exec jekyll build
   ```

1. **Deprecations**:

   Bootstrap 5 vyžaduje **Dart Sass** (`sass-embedded`).

   Deprecation warningy o barevných funkcích pocházejí z upstreamu Bootstrapu
   a jsou očekávané, nezakrývej je.
1. **Vizuální ověření**:

   Zkontroluj, zda nedošlo k regresi rozpadu stylů v hlavičce, patičce nebo
   responzivním menu navbaru.
