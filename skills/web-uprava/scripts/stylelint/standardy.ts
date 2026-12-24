/**
 * Stylelint podle ~/weby/knowledge/standardy/architektura-a-vykon.md, oddíl
 * „Jednotky a typografie“. Spouští ho spust_stylelint.sh (skill web-uprava).
 *
 * Výjimka z pravidla se píše jen komentářem s důvodem, který odkazuje na
 * standard, např.
 *   /* stylelint-disable-next-line unit-disallowed-list -- cíl 24 px (SC 2.5.8) *\/
 * Komentář bez důvodu nebo zbytečný komentář je chyba.
 */
const PX_SMI = [
  /^border/, // tloušťka čar
  /^outline/,
  /^column-rule/,
  /^text-decoration-thickness$/,
  'box-shadow', // stíny a rozmazání
  'text-shadow',
  'filter',
  'backdrop-filter',
  /^min-(width|height|inline-size|block-size)$/, // minimální velikost cílů
];

/** Fyzické vlastnosti s logickou náhradou. */
const FYZICKE = [
  /^(margin|padding|scroll-margin|scroll-padding)-(top|right|bottom|left)$/,
  /^border-(top|right|bottom|left)(-(width|style|color))?$/,
  /^border-(top|bottom)-(left|right)-radius$/,
  /^(top|right|bottom|left)$/,
  /^(min-|max-)?(width|height)$/,
  // overflow-x/y bez náhrady: overflow-inline/block nejsou Baseline (jen Firefox).
  /^overscroll-behavior-[xy]$/,
];

/** Vlastnosti, jejichž hodnoty mají být design tokeny (custom properties). */
const TOKENY = [
  'font-size',
  '/^(margin|padding)(-(inline|block|top|right|bottom|left)(-(start|end))?)?$/',
  '/^(row-|column-)?gap$/',
];

export default {
  plugins: ['stylelint-declaration-strict-value'],
  reportDescriptionlessDisables: true,
  reportNeedlessDisables: true,
  reportInvalidScopeDisables: true,
  rules: {
    // `px` jen u čar, stínů, rozmazání a minimální velikosti cílů; `vh` nahrazuje `dvh`/`svh`.
    'unit-disallowed-list': [['px', 'vh'], { ignoreProperties: { px: PX_SMI } }],
    'declaration-property-unit-allowed-list': {
      'font-size': ['rem', 'em', '%', 'vw', 'vi', 'cqi', 'cqw'],
      'line-height': [],
      'letter-spacing': ['em'],
      'word-spacing': ['em'],
    },
    // Breakpointy v `em` se zápisem rozsahu: `@media (width >= 40em)`.
    'media-feature-name-unit-allowed-list': { '/(width|height)$/': ['em'] },
    'media-feature-range-notation': 'context',
    // Logické vlastnosti (`margin-inline`, `inset-block-start`, `inline-size`) místo
    // fyzických. Strana obrazovky (pevná lišta vpravo dole) je výjimka s důvodem.
    'property-disallowed-list': [FYZICKE],
    'declaration-property-value-disallowed-list': {
      'text-align': ['left', 'right'],
      float: ['left', 'right'],
      clear: ['left', 'right'],
      resize: ['horizontal', 'vertical'],
    },
    // Opakované velikosti a mezery jako tokeny: `var(--…)`, `calc()` z tokenů, 0 a klíčová slova.
    'scale-unlimited/declaration-strict-value': [
      TOKENY,
      {
        ignoreValues: [
          '0', 'auto', 'inherit', 'initial', 'unset', 'revert', 'normal', 'smaller', 'larger',
          '/^-?[0-9.]+(em|lh|rlh|%)$/', // vázané na text nebo rodiče: tokeny nejsou potřeba
          '/^calc\\((?!.*[0-9.]+(rem|px|vw|vh|dvh|svh|vi|cqi)).*var\\(--/', // výpočet z tokenů
          '/^clamp\\(.*var\\(--/',
        ],
        ignoreFunctions: false,
      },
    ],
  },
  overrides: [
    {
      files: ['**/*.astro', '**/*.html', '**/*.htm', '**/*.vue', '**/*.svelte'],
      customSyntax: 'postcss-html',
    },
  ],
};
