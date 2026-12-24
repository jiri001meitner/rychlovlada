// Typy jen těch částí balíků, které kontroly používají. Balíky leží v cache
// (ensure.sh), ne v projektu, takže jejich vlastní typy kontrola nevidí.
export interface Stranka {
  goto(url: string, volby: { waitUntil: 'networkidle' }): Promise<unknown>;
  waitForTimeout(ms: number): Promise<void>;
  close(): Promise<void>;
}

export interface VolbyKontextu {
  viewport: { width: number; height: number };
  colorScheme: string;
  extraHTTPHeaders?: Record<string, string>;
  storageState?: string;
}

interface Kontext {
  newPage(): Promise<Stranka>;
  close(): Promise<void>;
}

interface Prohlizec {
  newContext(volby: VolbyKontextu): Promise<Kontext>;
  close(): Promise<void>;
}

export interface Chromium {
  executablePath(): string;
  launch(volby: { executablePath: string }): Promise<Prohlizec>;
}

export interface Playwright {
  chromium: Chromium;
}

interface Poruseni {
  id: string;
  impact?: string | null;
  help: string;
  nodes: unknown[];
}

interface Axe {
  withTags(tagy: string[]): Axe;
  analyze(): Promise<{ violations: Poruseni[] }>;
}

export interface AxeModul {
  default: new (volby: { page: Stranka }) => Axe;
}

export interface ZpravaHtml {
  results: {
    messages: { severity: number; line: number; column: number; ruleId: string; message: string }[];
  }[];
}

interface Validator {
  validateString(html: string, nazev: string): Promise<ZpravaHtml>;
  validateFile(soubor: string): Promise<ZpravaHtml>;
}

export interface HtmlValidateModul {
  HtmlValidate: new (konfigurace: { extends: string[] }) => Validator;
}

export interface ZpravaLighthouse {
  categories: Record<string, { score: number | null } | undefined>;
  audits: Record<string, { numericValue?: number } | undefined>;
}
