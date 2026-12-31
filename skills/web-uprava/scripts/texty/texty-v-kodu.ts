import type TS from '@typescript/typescript6';
import { ts } from './typescript.ts';

/** Atributy, vlastnosti a parametry, jejichž hodnotu návštěvník čte nebo slyší. */
const LIDSKE = new Set([
  'alt', 'title', 'label', 'placeholder', 'summary', 'caption', 'description', 'headline', 'name', 'text', 'jobTitle',
  'aria-label', 'aria-description', 'aria-placeholder', 'aria-roledescription', 'aria-valuetext',
  'data-lightbox-alt', 'ogImageAlt', 'nazev', 'popis', 'popisek', 'creditText',
]);
/** Atributy se strojovou hodnotou; `name` je tu klíč a `data-posun-x` důvod pro kontrolu přetékání. */
const STROJOVE = new Set(['class', 'class:list', 'sizes', 'content', 'media', 'type', 'name', 'property', 'viewBox', 'points', 'rel', 'id', 'aria-describedby', 'aria-labelledby', 'aria-controls', 'data-posun-x']);
const VYBER = /^(querySelector(All)?|closest|matches|getElementById)$/;

/** Vlastnosti prvku, kterými skript mění text na stránce. */
const ZAPIS = new Set(['textContent', 'innerText', 'innerHTML', 'ariaLabel', 'title', 'alt', 'placeholder']);

const PISMENO = /\p{L}/u;
const DIAKRITIKA = /[ěščřžýáíéúůťďňĚŠČŘŽÝÁÍÉÚŮŤĎŇ]/;
/** Strojový název (`send_inquiry`) není slovo. */
const STROJOVY = /^[a-z0-9]+(_[a-z0-9]+)+$/;
const DVE_SLOVA = /\p{L}{2,}[\s\u00a0]+\p{L}{2,}/u;

export interface Nalez {
  readonly radek: number;
  readonly text: string;
}

function jmeno(uzel: TS.Node | undefined, zdroj: TS.SourceFile): string {
  return uzel ? uzel.getText(zdroj).replace(/^['"]|['"]$/g, '') : '';
}

/** Hláška pro vývojáře (výjimka, konzole), výběr prvků a adresa modulu nejsou text webu. */
function mimoWeb(uzel: TS.Node, zdroj: TS.SourceFile): boolean {
  for (let u = uzel.parent; u && !ts.isBlock(u) && !ts.isJsxElement(u); u = u.parent) {
    if (ts.isThrowStatement(u) || ts.isImportDeclaration(u) || ts.isLiteralTypeNode(u)) return true;
    if (ts.isJsxAttribute(u)) return STROJOVE.has(jmeno(u.name, zdroj));
    if (!ts.isCallExpression(u)) continue;
    const volani = u.expression.getText(zdroj);
    if (volani.startsWith('console.') || VYBER.test(volani.split('.').at(-1) ?? '')) return true;
  }
  return false;
}

/** Je hodnota přiřazená vlastnosti nebo atributu, který se čte (`alt="…"`, `label: '…'`)? */
function lidska(uzel: TS.Node, zdroj: TS.SourceFile): boolean {
  let u = uzel.parent;
  while (u && (ts.isJsxExpression(u) || ts.isTemplateExpression(u) || ts.isTemplateSpan(u) || ts.isBinaryExpression(u))) u = u.parent;
  return !!u && (ts.isPropertyAssignment(u) || ts.isJsxAttribute(u)) && LIDSKE.has(jmeno(u.name, zdroj));
}

/** Zápis do stránky ze skriptu: `el.textContent = '…'`. */
function zapis(uzel: TS.Node): boolean {
  for (let u = uzel.parent; u && !ts.isStatement(u); u = u.parent) {
    if (ts.isBinaryExpression(u) && ts.isPropertyAccessExpression(u.left) && ZAPIS.has(u.left.name.text)) return !ts.isCallExpression(uzel.parent) && !ts.isElementAccessExpression(uzel.parent);
  }
  return false;
}

/** Texty pro návštěvníka zapsané přímo v TypeScriptu nebo TSX. */
function projdi(kod: string, tsx: boolean, posun: number): Nalez[] {
  const druh = tsx ? ts.ScriptKind.TSX : ts.ScriptKind.TS;
  const zdroj = ts.createSourceFile(tsx ? 'x.tsx' : 'x.ts', kod, ts.ScriptTarget.Latest, true, druh);
  const { parseDiagnostics = [] } = zdroj as unknown as { parseDiagnostics?: readonly TS.Diagnostic[] };
  const [chyba] = parseDiagnostics;
  if (chyba) throw new Error(`kontrola souboru nerozumí: ${ts.flattenDiagnosticMessageText(chyba.messageText, ' ')} (znak ${chyba.start})`);
  const nalezy: Nalez[] = [];
  const pridej = (uzel: TS.Node, text: string): void => {
    nalezy.push({ radek: zdroj.getLineAndCharacterOfPosition(uzel.getStart(zdroj)).line + 1 + posun, text: text.trim().replace(/\s+/g, ' ') });
  };
  const navstiv = (uzel: TS.Node): void => {
    if (ts.isJsxText(uzel)) {
      const text = uzel.text.replace(/&\w+;/g, ' ');
      if (PISMENO.test(text)) pridej(uzel, text);
    } else if (ts.isStringLiteralLike(uzel) || ts.isTemplateHead(uzel) || ts.isTemplateMiddleOrTemplateTail(uzel)) {
      const text = uzel.text.replace(/<[^>]*>?/g, ' ');
      const podezrely = (DIAKRITIKA.test(text) && /\p{L}{2}/u.test(text)) || DVE_SLOVA.test(text) || (PISMENO.test(text) && !STROJOVY.test(text) && (lidska(uzel, zdroj) || zapis(uzel)));
      if (podezrely && !mimoWeb(uzel, zdroj)) pridej(uzel, text);
    }
    ts.forEachChild(uzel, navstiv);
  };
  navstiv(zdroj);
  return nalezy;
}

const radku = (text: string): number => text.split('\n').length - 1;
/** Vynechá část souboru, řádky zůstanou na svém místě. */
const prazdne = (text: string): string => '\n'.repeat(radku(text));

function astro(kod: string): Nalez[] {
  const casti = /^\s*---\n([\s\S]*?\n)?---(?:\n([\s\S]*))?$/.exec(kod);
  // Úvodní část `---` je nepovinná.
  const uvod = casti?.[1] ?? '';
  const telo = casti ? (casti[2] ?? '') : kod;
  const posun = radku(kod) - radku(telo);
  const skripty = [...telo.matchAll(/<script\b(?![^>]*\btype="(?!module))[^>]*>([\s\S]*?)<\/script>/g)].flatMap((m) =>
    projdi(m[1] ?? '', false, posun + radku(telo.slice(0, m.index))),
  );
  const html = telo
    .replace(/<!doctype[^>]*>/i, '')
    .replace(/<(script|style)\b[^>]*(?<!\/)>[\s\S]*?<\/\1>/g, (blok) => `<>${prazdne(blok)}</>`)
    .replace(/<!--[\s\S]*?-->/g, prazdne)
    // Zkrácený atribut `<X {prop}>` TSX nezná; rozbalení má stejný význam pro čtení textů.
    .replace(/(\s)\{(\w+)\}(?=[\s/>])/g, '$1{...$2}');
  return [...projdi(uvod, false, 1), ...projdi(`<>${html}</>`, true, posun), ...skripty];
}

export function textyVKodu(soubor: string, kod: string): Nalez[] {
  return soubor.endsWith('.astro') ? astro(kod) : projdi(kod, /\.[jt]sx$/.test(soubor), 0);
}
