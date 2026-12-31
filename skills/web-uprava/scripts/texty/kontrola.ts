/**
 * Texty pro návštěvníka patří do dat, ne do šablon a skriptů, a data musí jít přeložit
 * (standardy, oddíl „Oddělení dat, logiky a vzhledu“). Spouští se přes `spust_texty.sh`:
 *
 *   spust_texty.sh <projekt>          jen texty, které v kódu přibyly proti pushnutému stavu
 *   spust_texty.sh <projekt> --vse    celý web: nové, migrované a převedené weby
 *
 *   --jazyk cs                výchozí jazyk (složka `src/data/<jazyk>/`)
 *   --neprekladat title,label klíče společných údajů, které se nepřekládají (navíc k výchozím)
 *   --volne titulky           klíče, které si každý jazyk člení sám
 *
 * Výsledek: 0 = bez nálezu, 1 = nález, 2 = není co kontrolovat (NOT TESTED).
 */
import fs from 'node:fs';
import path from 'node:path';
import { parseArgs } from 'node:util';
import { lepeneTexty, rozdily, textyVUdajich } from './preklady.ts';
import { textyVKodu, type Nalez } from './texty-v-kodu.ts';
import { git, pridane, type NalezSouboru } from './zmeny.ts';

const DATA = path.join('src', 'data');
const KOD = /^src\/.+\.(astro|[jt]sx?)$/;
const MIMO = /^src\/data\/|\.(test|spec|d)\.ts$/;
const NEUMI = /^src\/.+\.(vue|svelte|njk|liquid|html)$/;
const JAZYK = /^[a-z]{2,3}(-[a-z0-9]{2,8})*$/i;
/** Vlastní jména a adresa. */
const JMENA = ['name', 'author', 'photo', 'street'];

const { values: volby, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    vse: { type: 'boolean', default: false },
    jazyk: { type: 'string', default: 'cs' },
    neprekladat: { type: 'string', default: '' },
    volne: { type: 'string', default: '' },
  },
});
const koren = path.resolve(positionals[0] ?? '.');
const seznam = (hodnota: string): string[] => hodnota.split(',').filter(Boolean);
const nacti = (soubor: string): unknown => JSON.parse(fs.readFileSync(path.join(koren, DATA, soubor), 'utf8'));
const jsony = (slozka: string): string[] => fs.readdirSync(path.join(koren, DATA, slozka)).filter((s) => s.endsWith('.json')).toSorted();

const varovani: string[] = [];
function hledej(soubor: string, kod: string): Nalez[] {
  if (!KOD.test(soubor) || MIMO.test(soubor)) return [];
  try {
    return textyVKodu(soubor, kod);
  } catch (chyba) {
    varovani.push(`${soubor}: NOT TESTED, ${chyba instanceof Error ? chyba.message : String(chyba)}`);
    return [];
  }
}

/** Údaje a složky jazyků ve formátu JSON; texty v `.ts` hlídají typy a testy projektu. */
function kontrolaDat(): string[] {
  if (!fs.existsSync(path.join(koren, DATA))) return volby.vse ? ['chybí src/data/'] : [];
  const jazyky = fs.readdirSync(path.join(koren, DATA), { withFileTypes: true })
    .filter((d) => d.isDirectory() && JAZYK.test(d.name) && jsony(d.name).length > 0)
    .map((d) => d.name);
  const nalezy: string[] = [];
  if (volby.vse) {
    if (!jazyky.includes(volby.jazyk)) nalezy.push(`chybí texty výchozího jazyka v src/data/${volby.jazyk}/`);
    const neprekladat = new Set([...JMENA, ...seznam(volby.neprekladat)]);
    for (const s of jsony('')) nalezy.push(...textyVUdajich(nacti(s), neprekladat).map((n) => `src/data/${s}${n} patří do složky jazyka`));
  }
  const vzory = jazyky.includes(volby.jazyk) ? jsony(volby.jazyk) : [];
  const volne = new Set(seznam(volby.volne));
  for (const jazyk of jazyky) {
    const soubory = jsony(jazyk);
    for (const s of soubory) nalezy.push(...lepeneTexty(nacti(`${jazyk}/${s}`)).map((n) => `src/data/${jazyk}/${s}${n} je prázdný nebo má na kraji mezeru (lepená věta)`));
    if (vzory.length === 0) continue;
    for (const s of new Set([...vzory, ...soubory])) {
      if (!vzory.includes(s) || !soubory.includes(s)) nalezy.push(`src/data/${jazyk}/${s}: soubor není ve všech jazycích`);
      else nalezy.push(...rozdily(nacti(`${volby.jazyk}/${s}`), nacti(`${jazyk}/${s}`), volne).map((n) => `src/data/${jazyk}/${s}${n}`));
    }
  }
  return nalezy;
}

const soubory = git(koren, 'ls-files', '-z', '-co', '--exclude-standard', 'src').split('\0').filter((s) => s && fs.existsSync(path.join(koren, s)));
const kod = soubory.filter((s) => KOD.test(s) && !MIMO.test(s));
const neumi = soubory.filter((s) => NEUMI.test(s)).length;
const vsechny: NalezSouboru[] = kod.flatMap((soubor) => hledej(soubor, fs.readFileSync(path.join(koren, soubor), 'utf8')).map((n) => ({ soubor, ...n })));
const spatne = volby.vse ? vsechny : pridane(koren, vsechny, hledej);
const nalezy = [...spatne.map((n) => `${n.soubor}:${n.radek} „${n.text}“ patří do src/data/`), ...kontrolaDat(), ...(volby.vse ? varovani : [])];

for (const n of nalezy) console.log(`kontrola_textu: FAIL ${n}`);
if (!volby.vse) for (const v of new Set(varovani)) console.log(`kontrola_textu: VAROVÁNÍ ${v}`);
if (neumi > 0) console.log(`kontrola_textu: NOT TESTED ${neumi} souborů jiných šablon (vue, svelte, njk, liquid, html), projdi je ručně`);
if (kod.length === 0) {
  console.log('kontrola_textu: NOT TESTED, v src/ není žádná šablona ani skript');
  process.exitCode = 2;
} else {
  const dluh = volby.vse ? '' : `, starších textů v kódu ${vsechny.length - spatne.length}`;
  console.log(`kontrola_textu: ${nalezy.length > 0 ? 'FAIL' : 'PASS'} (${path.basename(koren)}, souborů ${kod.length}, nálezů ${nalezy.length}${dluh})`);
  if (nalezy.length > 0) process.exitCode = 1;
}
