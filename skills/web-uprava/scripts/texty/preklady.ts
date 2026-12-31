/** Kontrola přeložitelnosti: společné údaje bez textů, jazyky se stejnými klíči a místy `{klíč}`. */

const TEXT = /[ěščřžýáíéúůťďňĚŠČŘŽÝÁÍÉÚŮŤĎŇ]|\p{L}{2,}[\s\u00a0]+\p{L}{2,}/u;

const jeObjekt = (x: unknown): x is Record<string, unknown> => typeof x === 'object' && x !== null;

/** Texty ve společných údajích (patří do složky jazyka). */
export function textyVUdajich(data: unknown, neprekladat: ReadonlySet<string>, cesta = '', klic = ''): string[] {
  if (typeof data === 'string') return !neprekladat.has(klic) && TEXT.test(data) ? [`${cesta}: „${data.slice(0, 60)}“`] : [];
  if (Array.isArray(data)) return data.flatMap((x, i) => textyVUdajich(x, neprekladat, `${cesta}[${i}]`, klic));
  return jeObjekt(data) ? Object.entries(data).flatMap(([k, x]) => textyVUdajich(x, neprekladat, `${cesta}.${k}`, k)) : [];
}

/** Mezera na kraji textu prozrazuje větu lepenou z kousků; části jednoho odstavce v poli ji mít smí. */
export function lepeneTexty(data: unknown, cesta = ''): string[] {
  if (typeof data === 'string') return data !== data.trim() || !data ? [`${cesta}: „${data.slice(0, 60)}“`] : [];
  if (Array.isArray(data) && data.some(jeObjekt)) return data.flatMap((x, i) => (jeObjekt(x) ? lepeneTexty(x, `${cesta}[${i}]`) : []));
  return jeObjekt(data) ? Object.entries(data).flatMap(([k, x]) => lepeneTexty(x, `${cesta}.${k}`)) : [];
}

const mista = (text: string): string => [...new Set(text.match(/\{\w+\}/g) ?? [])].toSorted().join(' ');

/** Čím se překlad liší od výchozího jazyka ve stavbě: klíče, počty položek, místa `{klíč}`; klíče `volne` si jazyk člení sám. */
export function rozdily(vzor: unknown, preklad: unknown, volne: ReadonlySet<string>, cesta = ''): string[] {
  if (typeof vzor === 'string' && typeof preklad === 'string') {
    return mista(vzor) === mista(preklad) ? [] : [`${cesta}: místa „${mista(vzor)}“ × „${mista(preklad)}“`];
  }
  if (Array.isArray(vzor) !== Array.isArray(preklad) || jeObjekt(vzor) !== jeObjekt(preklad)) return [`${cesta}: jiný typ nebo chybí`];
  if (!jeObjekt(vzor) || !jeObjekt(preklad)) return vzor === preklad ? [] : [`${cesta}: chybí nebo jiná hodnota`];
  // Odstavec s odkazy má v jiném jazyce jiné pořadí i počet částí.
  if (Array.isArray(vzor) && vzor.some((x) => typeof x === 'string') && vzor.some(jeObjekt)) return [];
  return [...new Set([...Object.keys(vzor), ...Object.keys(preklad)])]
    .filter((k) => !volne.has(k))
    .flatMap((k) => rozdily(vzor[k], preklad[k], volne, `${cesta}.${k}`));
}
