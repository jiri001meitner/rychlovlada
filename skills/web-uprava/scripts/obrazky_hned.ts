/// <reference lib="dom" />
// Stránka po obnovení neproblikne a obrázky neposkočí. Běží před každým
// vykreslením, než se stránka načte. Vkládá ho otisky_medii.py.
(() => {
  const hotove = new WeakSet();
  const krok = () => {
    // Poměr stran z atributů width a height platí i po načtení. Zmenšený
    // soubor ho má zaokrouhlený a zlomky pixelů by posunuly celou stránku.
    // Nejdřív vše přečíst, pak zapsat: střídání by pokaždé přepočítalo styly.
    const nove = [...document.images].filter((obrazek) => !hotove.has(obrazek));
    const pomery = nove.map((obrazek) => getComputedStyle(obrazek).aspectRatio);
    nove.forEach((obrazek, i) => {
      hotove.add(obrazek);
      const pomer = pomery[i] ?? '';
      const vlastni = obrazek.parentElement?.querySelector(':scope > source[width]');
      if (pomer.startsWith('auto ') && !vlastni) obrazek.style.aspectRatio = pomer.slice(5);
    });
    // Líný obrázek z mezipaměti Firefox vykreslí až po prvním snímku. Je-li
    // v okně, načte se hned; ostatní zůstanou líné.
    const videt = [...document.images].filter((obrazek) => {
      if (obrazek.loading !== 'lazy') return false;
      const { width, top, bottom } = obrazek.getBoundingClientRect();
      return width > 0 && top <= innerHeight && bottom >= 0;
    });
    for (const obrazek of videt) {
      obrazek.decoding = 'sync';
      obrazek.loading = 'eager';
    }
    if (document.readyState !== 'complete') requestAnimationFrame(krok);
  };
  requestAnimationFrame(krok);
})();
