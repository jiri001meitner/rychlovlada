/**
 * Parser TypeScriptu z mezipaměti; cestu předá `spust_texty.sh`, projekt ho v závislostech mít nemusí.
 * TypeScript 7 klasické rozhraní parseru nemá, Microsoft ho vydává jako `@typescript/typescript6`.
 */
import { createRequire } from 'node:module';
import type TS from '@typescript/typescript6';

const cesta = process.env['TEXTY_TYPESCRIPT'];
if (!cesta) throw new Error('spusť kontrolu přes spust_texty.sh');
export const ts = createRequire(import.meta.url)(cesta) as typeof TS;
