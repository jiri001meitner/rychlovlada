/** Texty jazyka v TypeScriptu převedené na obyčejná data, aby je šlo porovnat; soubor se nespouští. */
import type TS from '@typescript/typescript6';
import { ts } from './typescript.ts';

export interface TextyTs {
  readonly data: Record<string, unknown>;
  /** Místa, kde soubor s texty počítá nebo skládá věty. */
  readonly vypocty: string[];
}

function parser(kod: string): TS.SourceFile {
  return ts.createSourceFile('x.ts', kod, ts.ScriptTarget.Latest, true, ts.ScriptKind.TS);
}

function rozbal(uzel: TS.Expression): TS.Expression {
  let u = uzel;
  while (ts.isAsExpression(u) || ts.isSatisfiesExpression(u) || ts.isParenthesizedExpression(u)) u = u.expression;
  return u;
}

/** Části odkazu na společný údaj (`COMPANY.phone['sk'].href`); jiný výraz odkaz není. */
function odkaz(u: TS.Expression): string[] | undefined {
  if (ts.isIdentifier(u)) return [u.text];
  if (ts.isPropertyAccessExpression(u)) return odkaz(u.expression)?.concat(u.name.text);
  if (ts.isElementAccessExpression(u) && ts.isStringLiteralLike(u.argumentExpression)) return odkaz(u.expression)?.concat(u.argumentExpression.text);
  return undefined;
}

/** Odkaz se v porovnání chová jako pojmenované místo; údaj ve vlastním jazyce (`.sk`, `.en`) je v každém jazyce totéž místo. */
export function nactiTs(kod: string, jazyk = ''): TextyTs {
  const misto = (u: TS.Expression): string | undefined => {
    const casti = odkaz(u);
    return casti && `{${casti.map((c) => (c.toLowerCase() === jazyk ? 'jazyk' : c)).join('_')}}`;
  };
  const zdroj = parser(kod);
  const vypocty: string[] = [];
  const vypocet = (u: TS.Node): string => {
    vypocty.push(`:${zdroj.getLineAndCharacterOfPosition(u.getStart()).line + 1} „${u.getText().replace(/\s+/g, ' ').slice(0, 60)}“`);
    return '{vypocet}';
  };
  const hodnota = (vyraz: TS.Expression): unknown => {
    const u = rozbal(vyraz);
    if (ts.isStringLiteralLike(u)) return u.text;
    if (ts.isNumericLiteral(u)) return Number(u.text);
    const jako = misto(u);
    if (jako) return jako;
    if (ts.isTemplateExpression(u)) {
      return u.head.text + u.templateSpans.map((s) => (misto(s.expression) ?? vypocet(s.expression)) + s.literal.text).join('');
    }
    if (ts.isArrayLiteralExpression(u)) return u.elements.map(hodnota);
    if (ts.isObjectLiteralExpression(u)) {
      return Object.fromEntries(u.properties.map((p): [string, unknown] => {
        if (ts.isPropertyAssignment(p)) return [p.name.getText().replace(/^['"]|['"]$/g, ''), hodnota(p.initializer)];
        if (ts.isShorthandPropertyAssignment(p)) return [p.name.text, `{${p.name.text}}`];
        return [p.getText(), vypocet(p)];
      }));
    }
    return [ts.SyntaxKind.TrueKeyword, ts.SyntaxKind.FalseKeyword, ts.SyntaxKind.NullKeyword].includes(u.kind) ? u.getText() : vypocet(u);
  };
  const data: Record<string, unknown> = {};
  for (const prikaz of zdroj.statements) {
    if (ts.isVariableStatement(prikaz)) {
      for (const d of prikaz.declarationList.declarations) if (d.initializer) data[d.name.getText()] = hodnota(d.initializer);
    } else if (ts.isExportAssignment(prikaz)) {
      data['default'] = hodnota(prikaz.expression);
    } else if (!ts.isImportDeclaration(prikaz) && !ts.isTypeAliasDeclaration(prikaz) && !ts.isInterfaceDeclaration(prikaz)) {
      vypocet(prikaz);
    }
  }
  return { data, vypocty };
}

/** Výchozí jazyk = první položka pole `LOCALES` v `src/data/jazyky.ts`, malými písmeny jako složka. */
export function vychoziJazyk(kod: string): string | undefined {
  const pole = nactiTs(kod).data['LOCALES'];
  const [prvni] = Array.isArray(pole) ? (pole as unknown[]) : [];
  return typeof prvni === 'string' ? prvni.toLowerCase() : undefined;
}
