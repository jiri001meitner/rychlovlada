/** Texty, které v kódu přibyly proti poslednímu pushnutému stavu; starý dluh změnu nezastaví. */
import { execFileSync } from 'node:child_process';
import type { Nalez } from './texty-v-kodu.ts';

export interface NalezSouboru extends Nalez {
  readonly soubor: string;
}

export function git(koren: string, ...args: string[]): string {
  return execFileSync('git', ['-C', koren, ...args], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024, stdio: ['ignore', 'pipe', 'ignore'] });
}

const radky = (text: string): string[] => text.split('\0').filter(Boolean);

/** Prázdný strom gitu: projekt bez commitu nemá proti čemu porovnávat, nové je všechno. */
const PRAZDNY = '4b825dc642cb6eb9a060e54bf8d69288fbee4904';

/** Společný předek s pushnutou větví, bez ní poslední commit. */
function zaklad(koren: string): string {
  for (const dotaz of [['merge-base', 'HEAD', '@{upstream}'], ['rev-parse', '--verify', 'HEAD']]) {
    try {
      return git(koren, ...dotaz).trim();
    } catch {
      // bez vzdálené větve, nebo bez commitu
    }
  }
  return PRAZDNY;
}

/** Text přesunutý mezi soubory nový není, proto se porovnávají všechny změněné soubory dohromady. */
export function pridane(koren: string, nalezy: readonly NalezSouboru[], hledej: (soubor: string, kod: string) => Nalez[]): NalezSouboru[] {
  const od = zaklad(koren);
  const zmenene = radky(git(koren, 'diff', '-z', '--name-only', '--no-renames', '--relative', od));
  const nove = new Set([...zmenene, ...radky(git(koren, 'ls-files', '-z', '-o', '--exclude-standard'))]);
  const drive = new Map<string, number>();
  for (const soubor of zmenene) {
    let kod = '';
    try {
      kod = git(koren, 'show', `${od}:./${soubor}`);
    } catch {
      continue; // v základu ještě nebyl
    }
    for (const { text } of hledej(soubor, kod)) drive.set(text, (drive.get(text) ?? 0) + 1);
  }
  return nalezy.filter(({ soubor, text }) => {
    if (!nove.has(soubor)) return false;
    const zbyva = drive.get(text) ?? 0;
    drive.set(text, zbyva - 1);
    return zbyva <= 0;
  });
}
