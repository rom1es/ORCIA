import React from "react";

type TokenKind =
  | "cmd" | "char" | "ws" | "lbrace" | "rbrace"
  | "sup" | "sub" | "amp" | "newline" | "lbracket" | "rbracket";

interface LatexToken { readonly kind: TokenKind; readonly value: string; }
interface ParsedAtom { node: React.ReactElement; movableLimits: boolean; }

const MAX_DEPTH = 32;

const GREEK_SYMBOLS: Record<string, string> = {
  alpha: "\u03B1", beta: "\u03B2", gamma: "\u03B3", delta: "\u03B4", epsilon: "\u03F5", varepsilon: "\u03B5",
  zeta: "\u03B6", eta: "\u03B7", theta: "\u03B8", vartheta: "\u03D1", iota: "\u03B9", kappa: "\u03BA",
  lambda: "\u03BB", mu: "\u03BC", nu: "\u03BD", xi: "\u03BE", omicron: "\u03BF", pi: "\u03C0", varpi: "\u03D6",
  rho: "\u03C1", varrho: "\u03F1", sigma: "\u03C3", varsigma: "\u03C2", tau: "\u03C4", upsilon: "\u03C5",
  phi: "\u03D5", varphi: "\u03C6", chi: "\u03C7", psi: "\u03C8", omega: "\u03C9",
  Gamma: "\u0393", Delta: "\u0394", Theta: "\u0398", Lambda: "\u039B", Xi: "\u039E", Pi: "\u03A0",
  Sigma: "\u03A3", Upsilon: "\u03A5", Phi: "\u03A6", Psi: "\u03A8", Omega: "\u03A9",
};

const MATH_SYMBOLS: Record<string, string> = {
  infty: "\u221E", sum: "\u2211", prod: "\u220F", coprod: "\u2210",
  int: "\u222B", iint: "\u222C", iiint: "\u222D", oint: "\u222E",
  bigcup: "\u22C3", bigcap: "\u22C2", bigoplus: "\u2A01", bigotimes: "\u2A02",
  partial: "\u2202", nabla: "\u2207", pm: "\u00B1", mp: "\u2213", times: "\u00D7", div: "\u00F7",
  cdot: "\u00B7", cdots: "\u22EF", ldots: "\u2026", dots: "\u2026", vdots: "\u22EE", ddots: "\u22F1",
  le: "\u2264", leq: "\u2264", ge: "\u2265", geq: "\u2265", ne: "\u2260", neq: "\u2260",
  approx: "\u2248", equiv: "\u2261", sim: "\u223C", simeq: "\u2243", cong: "\u2245", propto: "\u221D",
  ll: "\u226A", gg: "\u226B", in: "\u2208", notin: "\u2209", ni: "\u220B",
  subset: "\u2282", subseteq: "\u2286", supset: "\u2283", supseteq: "\u2287",
  cup: "\u222A", cap: "\u2229", setminus: "\u2216", emptyset: "\u2205", varnothing: "\u2205",
  forall: "\u2200", exists: "\u2203", nexists: "\u2204", neg: "\u00AC", lnot: "\u00AC",
  land: "\u2227", wedge: "\u2227", lor: "\u2228", vee: "\u2228",
  to: "\u2192", rightarrow: "\u2192", leftarrow: "\u2190", leftrightarrow: "\u2194",
  Rightarrow: "\u21D2", Leftarrow: "\u21D0", Leftrightarrow: "\u21D4",
  implies: "\u27F9", iff: "\u27FA", mapsto: "\u21A6", uparrow: "\u2191", downarrow: "\u2193",
  circ: "\u2218", bullet: "\u2022", star: "\u22C6", oplus: "\u2295", otimes: "\u2297",
  perp: "\u22A5", parallel: "\u2225", angle: "\u2220", triangle: "\u25B3", deg: "\u00B0",
  aleph: "\u2135", hbar: "\u210F", ell: "\u2113", Re: "\u211C", Im: "\u2111",
  langle: "\u27E8", rangle: "\u27E9", lfloor: "\u230A", rfloor: "\u230B", lceil: "\u2308", rceil: "\u2309",
  "|": "\u2016", "{": "{", "}": "}", "%": "%", "$": "$", "&": "&", "_": "_", "#": "#",
  prime: "\u2032", mid: "\u2223", backslash: "\\",
};

const NAMED_FUNCTIONS = new Set([
  "sin", "cos", "tan", "cot", "sec", "csc", "arcsin", "arccos", "arctan", "sinh", "cosh", "tanh",
  "log", "ln", "lg", "exp", "lim", "limsup", "liminf", "max", "min", "sup", "inf",
  "det", "gcd", "lcm", "mod", "bmod", "arg", "dim", "ker", "hom", "Pr",
]);

const MOVABLE_LIMIT_OPS = new Set([
  "sum", "prod", "coprod", "bigcup", "bigcap", "bigoplus", "bigotimes",
  "lim", "limsup", "liminf", "max", "min", "sup", "inf",
]);

const BLACKBOARD_MAP: Record<string, string> = {
  A: "\u{1D538}", B: "\u{1D539}", C: "\u2102", D: "\u{1D53B}", E: "\u{1D53C}", F: "\u{1D53D}",
  G: "\u{1D53E}", H: "\u210D", I: "\u{1D540}", J: "\u{1D541}", K: "\u{1D542}", L: "\u{1D543}",
  M: "\u{1D544}", N: "\u2115", O: "\u{1D546}", P: "\u2119", Q: "\u211A", R: "\u211D",
  S: "\u{1D54A}", T: "\u{1D54B}", U: "\u{1D54C}", V: "\u{1D54D}", W: "\u{1D54E}", X: "\u{1D54F}",
  Y: "\u{1D550}", Z: "\u2124",
};

const CALLIGRAPHIC_MAP: Record<string, string> = {
  A: "\u{1D49C}", B: "\u212C", C: "\u{1D49E}", D: "\u{1D49F}", E: "\u2130", F: "\u2131",
  G: "\u{1D4A2}", H: "\u210B", I: "\u2110", J: "\u{1D4A5}", K: "\u{1D4A6}", L: "\u2112",
  M: "\u2133", N: "\u{1D4A9}", O: "\u{1D4AA}", P: "\u{1D4AB}", Q: "\u{1D4AC}", R: "\u211B",
  S: "\u{1D4AE}", T: "\u{1D4AF}", U: "\u{1D4B0}", V: "\u{1D4B1}", W: "\u{1D4B2}", X: "\u{1D4B3}",
  Y: "\u{1D4B4}", Z: "\u{1D4B5}",
};

const ACCENT_MAP: Record<string, { char: string; tag: "mover" | "munder" }> = {
  hat: { char: "\u0302", tag: "mover" }, widehat: { char: "\u005E", tag: "mover" },
  bar: { char: "\u00AF", tag: "mover" }, overline: { char: "\u00AF", tag: "mover" },
  tilde: { char: "\u02DC", tag: "mover" }, widetilde: { char: "\u02DC", tag: "mover" },
  vec: { char: "\u2192", tag: "mover" }, dot: { char: "\u02D9", tag: "mover" },
  ddot: { char: "\u00A8", tag: "mover" }, underline: { char: "\u005F", tag: "munder" },
};

const SPACING_MAP: Record<string, string> = {
  ",": "0.167em", ";": "0.278em", ":": "0.222em", "!": "-0.167em",
  quad: "1em", qquad: "2em", " ": "0.25em",
};

const SILENT_CMDS = new Set([
  "big", "Big", "bigg", "Bigg", "bigl", "bigr", "Bigl", "Bigr", "biggl", "biggr", "Biggl", "Biggr",
  "displaystyle", "textstyle", "scriptstyle", "scriptscriptstyle", "limits", "nolimits", "allowbreak",
]);

const ENV_DELIMS: Record<string, readonly [string, string]> = {
  pmatrix: ["(", ")"], bmatrix: ["[", "]"], Bmatrix: ["{", "}"], vmatrix: ["|", "|"],
  Vmatrix: ["\u2016", "\u2016"], matrix: ["", ""], smallmatrix: ["", ""], cases: ["{", ""],
  aligned: ["", ""], align: ["", ""], "align*": ["", ""], gathered: ["", ""], array: ["", ""],
};

const SINGLE_CHAR_KINDS: Record<string, TokenKind> = {
  "{": "lbrace", "}": "rbrace", "^": "sup", _: "sub", "&": "amp", "[": "lbracket", "]": "rbracket",
};

function tokenizeLatex(input: string): LatexToken[] {
  const tokens: LatexToken[] = [];
  let i = 0;
  while (i < input.length) {
    const ch = input[i]!;
    if (ch === "\\") {
      if (i + 1 >= input.length) {
        tokens.push({ kind: "char", value: "\\" });
        i += 1;
        continue;
      }
      const next = input[i + 1]!;
      if (next === "\\") {
        tokens.push({ kind: "newline", value: "\\\\" });
        i += 2;
        continue;
      }
      if (/[a-zA-Z]/.test(next)) {
        let j = i + 1;
        while (j < input.length && /[a-zA-Z]/.test(input[j]!)) j += 1;
        if (input[j] === "*" && (input.slice(i + 1, j) === "align" || input.slice(i + 1, j) === "frac")) j += 1;
        tokens.push({ kind: "cmd", value: input.slice(i + 1, j) });
        i = j;
      } else {
        tokens.push({ kind: "cmd", value: next });
        i += 2;
      }
      continue;
    }
    if (/\s/.test(ch)) {
      let j = i + 1;
      while (j < input.length && /\s/.test(input[j]!)) j += 1;
      tokens.push({ kind: "ws", value: " " });
      i = j;
      continue;
    }
    tokens.push({ kind: SINGLE_CHAR_KINDS[ch] ?? "char", value: ch });
    i += 1;
  }
  return tokens;
}

class LatexParser {
  private pos = 0;
  private keyCounter = 0;

  constructor(
    private readonly tokens: readonly LatexToken[],
    private readonly displayMode: boolean,
    private readonly keyPrefix: string,
  ) {}

  private el(tag: string, props: Record<string, unknown> | null, ...children: React.ReactNode[]): React.ReactElement {
    this.keyCounter += 1;
    return React.createElement(tag, { key: `${this.keyPrefix}-${tag}-${this.keyCounter}`, ...(props ?? {}) }, ...children);
  }

  private peek(): LatexToken | undefined { return this.tokens[this.pos]; }
  private skipWs(): void { while (this.tokens[this.pos]?.kind === "ws") this.pos += 1; }
  private wrapRow(nodes: React.ReactElement[]): React.ReactElement {
    return nodes.length === 1 ? nodes[0]! : this.el("mrow", null, ...nodes);
  }

  private readRawGroup(): string {
    this.skipWs();
    if (this.peek()?.kind === "lbrace") {
      this.pos += 1;
      let out = "";
      let depth = 1;
      while (this.pos < this.tokens.length && depth > 0) {
        const tok = this.tokens[this.pos++]!;
        if (tok.kind === "lbrace") { depth += 1; out += "{"; }
        else if (tok.kind === "rbrace") { depth -= 1; if (depth > 0) out += "}"; }
        else if (tok.kind === "cmd") out += MATH_SYMBOLS[tok.value] ?? GREEK_SYMBOLS[tok.value] ?? `\\${tok.value}`;
        else out += tok.value;
      }
      return out;
    }
    return this.tokens[this.pos++]?.value ?? "";
  }

  private readBracketGroup(depth: number): React.ReactElement | null {
    this.skipWs();
    if (this.peek()?.kind !== "lbracket") return null;
    this.pos += 1;
    const nodes = this.parseSequence(depth + 1, "rbracket");
    if (this.peek()?.kind === "rbracket") this.pos += 1;
    return this.wrapRow(nodes);
  }

  private readArg(depth: number): React.ReactElement {
    this.skipWs();
    if (this.peek()?.kind === "lbrace") {
      this.pos += 1;
      const nodes = this.parseSequence(depth + 1, "rbrace");
      if (this.peek()?.kind === "rbrace") this.pos += 1;
      return this.wrapRow(nodes);
    }
    return this.parseAtom(depth + 1)?.node ?? this.el("mrow", null);
  }

  private readDelimiter(): string {
    this.skipWs();
    const tok = this.peek();
    if (!tok) return "";
    this.pos += 1;
    if (tok.kind === "char") return tok.value === "." ? "" : tok.value;
    if (tok.kind === "cmd") return MATH_SYMBOLS[tok.value] ?? GREEK_SYMBOLS[tok.value] ?? tok.value;
    return tok.value;
  }

  parseRoot(): React.ReactElement[] { return this.parseSequence(0, null); }

  private parseSequence(depth: number, stopKind: TokenKind | null, stopCmd?: string): React.ReactElement[] {
    if (depth > MAX_DEPTH) return [];
    const items: React.ReactElement[] = [];
    while (this.pos < this.tokens.length) {
      this.skipWs();
      const tok = this.peek();
      if (!tok || (stopKind && tok.kind === stopKind)) break;
      if (stopCmd && tok.kind === "cmd" && tok.value === stopCmd) break;
      if (stopKind === "amp" && (tok.kind === "newline" || (tok.kind === "cmd" && tok.value === "end"))) break;
      if (tok.kind === "rbrace") { this.pos += 1; continue; }
      if (tok.kind === "cmd" && (tok.value === "right" || tok.value === "end") && stopCmd !== tok.value) break;
      items.push(this.parseScripted(depth));
    }
    return items;
  }

  private parseScripted(depth: number): React.ReactElement {
    const base = this.parseAtom(depth) ?? { node: this.el("mrow", null), movableLimits: false };
    let sub: React.ReactElement | null = null;
    let sup: React.ReactElement | null = null;
    while (this.pos < this.tokens.length) {
      this.skipWs();
      const tok = this.peek();
      if (tok?.kind === "sub" && !sub) { this.pos += 1; sub = this.readArg(depth); }
      else if (tok?.kind === "sup" && !sup) { this.pos += 1; sup = this.readArg(depth); }
      else break;
    }
    if (!sub && !sup) return base.node;
    const underOver = this.displayMode && base.movableLimits;
    if (sub && sup) return this.el(underOver ? "munderover" : "msubsup", null, base.node, sub, sup);
    if (sub) return this.el(underOver ? "munder" : "msub", null, base.node, sub);
    return this.el(underOver ? "mover" : "msup", null, base.node, sup!);
  }

  private parseEnvironment(depth: number): React.ReactElement {
    const envName = this.readRawGroup().trim();
    if (envName === "array") { this.skipWs(); if (this.peek()?.kind === "lbrace") this.readRawGroup(); }
    const rows: React.ReactElement[] = [];
    while (this.pos < this.tokens.length) {
      this.skipWs();
      if (!this.peek() || (this.peek()?.kind === "cmd" && this.peek()?.value === "end")) break;
      const cells: React.ReactElement[] = [];
      while (this.pos < this.tokens.length) {
        cells.push(this.el("mtd", null, ...this.parseSequence(depth + 1, "amp", "end")));
        if (this.peek()?.kind === "amp") { this.pos += 1; continue; }
        break;
      }
      rows.push(this.el("mtr", null, ...cells));
      if (this.peek()?.kind === "newline") this.pos += 1;
    }
    if (this.peek()?.kind === "cmd" && this.peek()?.value === "end") { this.pos += 1; this.readRawGroup(); }
    const table = this.el("mtable", null, ...rows);
    const [openDelim, closeDelim] = ENV_DELIMS[envName] ?? ["", ""];
    if (!openDelim && !closeDelim) return table;
    return this.el(
      "mrow",
      null,
      ...(openDelim ? [this.el("mo", { stretchy: "true" }, openDelim)] : []),
      table,
      ...(closeDelim ? [this.el("mo", { stretchy: "true" }, closeDelim)] : []),
    );
  }

  private parseCommand(cmd: string, depth: number): ParsedAtom {
    const plain = (node: React.ReactElement, movableLimits = false): ParsedAtom => ({ node, movableLimits });
    if (SILENT_CMDS.has(cmd)) return plain(this.el("mrow", null));
    if (cmd in SPACING_MAP) return plain(this.el("mspace", { width: SPACING_MAP[cmd] }));
    if (cmd === "frac" || cmd === "dfrac" || cmd === "tfrac" || cmd === "cfrac") {
      return plain(this.el("mfrac", null, this.readArg(depth), this.readArg(depth)));
    }
    if (cmd === "binom" || cmd === "dbinom" || cmd === "tbinom") {
      const num = this.readArg(depth);
      const den = this.readArg(depth);
      return plain(this.el(
        "mrow", null,
        this.el("mo", { stretchy: "true" }, "("),
        this.el("mfrac", { linethickness: "0" }, num, den),
        this.el("mo", { stretchy: "true" }, ")"),
      ));
    }
    if (cmd === "sqrt") {
      const index = this.readBracketGroup(depth);
      const body = this.readArg(depth);
      return plain(index ? this.el("mroot", null, body, index) : this.el("msqrt", null, body));
    }
    if (cmd === "left") {
      const openDelim = this.readDelimiter();
      const inner = this.parseSequence(depth + 1, null, "right");
      let closeDelim = "";
      if (this.peek()?.kind === "cmd" && this.peek()?.value === "right") { this.pos += 1; closeDelim = this.readDelimiter(); }
      return plain(this.el(
        "mrow", null,
        ...(openDelim ? [this.el("mo", { stretchy: "true" }, openDelim)] : []),
        ...inner,
        ...(closeDelim ? [this.el("mo", { stretchy: "true" }, closeDelim)] : []),
      ));
    }
    if (cmd === "begin") return plain(this.parseEnvironment(depth));
    if (cmd === "text" || cmd === "textrm" || cmd === "mbox") return plain(this.el("mtext", null, this.readRawGroup()));
    if (cmd === "operatorname") return plain(this.el("mi", { mathvariant: "normal" }, this.readRawGroup()));
    if (cmd === "pmod") {
      return plain(this.el(
        "mrow", null,
        this.el("mspace", { width: "0.5em" }), this.el("mo", null, "("),
        this.el("mi", { mathvariant: "normal" }, "mod"), this.el("mspace", { width: "0.25em" }),
        this.readArg(depth), this.el("mo", null, ")"),
      ));
    }
    if (cmd === "mathbb" || cmd === "mathcal") {
      const table = cmd === "mathbb" ? BLACKBOARD_MAP : CALLIGRAPHIC_MAP;
      return plain(this.el("mi", { mathvariant: "normal" }, Array.from(this.readRawGroup()).map((c) => table[c] ?? c).join("")));
    }
    const fontVariants: Record<string, string> = {
      mathbf: "bold", boldsymbol: "bold", mathrm: "normal", mathit: "italic", mathsf: "sans-serif", mathtt: "monospace",
    };
    if (cmd in fontVariants) return plain(this.el("mrow", { mathvariant: fontVariants[cmd] }, this.readArg(depth)));
    if (cmd in ACCENT_MAP) {
      const spec = ACCENT_MAP[cmd]!;
      const body = this.readArg(depth);
      const attr = spec.tag === "mover" ? { accent: "true" } : { accentunder: "true" };
      return plain(this.el(spec.tag, attr, body, this.el("mo", null, spec.char)));
    }
    if (cmd in GREEK_SYMBOLS) return plain(this.el("mi", null, GREEK_SYMBOLS[cmd]));
    if (cmd in MATH_SYMBOLS) return plain(this.el("mo", null, MATH_SYMBOLS[cmd]), MOVABLE_LIMIT_OPS.has(cmd));
    if (NAMED_FUNCTIONS.has(cmd)) return plain(this.el("mi", { mathvariant: "normal" }, cmd), MOVABLE_LIMIT_OPS.has(cmd));
    return plain(this.el("mtext", null, `\\${cmd}`));
  }

  private parseAtom(depth: number): ParsedAtom | null {
    this.skipWs();
    if (depth > MAX_DEPTH) return null;
    const tok = this.peek();
    if (!tok || tok.kind === "sub" || tok.kind === "sup") return null;
    if (tok.kind === "lbrace") {
      this.pos += 1;
      const nodes = this.parseSequence(depth + 1, "rbrace");
      if (this.peek()?.kind === "rbrace") this.pos += 1;
      return { node: this.wrapRow(nodes), movableLimits: false };
    }
    if (tok.kind === "cmd") { this.pos += 1; return this.parseCommand(tok.value, depth); }
    this.pos += 1;
    const ch = tok.value;
    if ((tok.kind === "char" || tok.kind === "lbracket" || tok.kind === "rbracket") && /[0-9]/.test(ch)) {
      let num = ch;
      while (this.peek()?.kind === "char" && /[0-9.]/.test(this.peek()!.value)) num += this.tokens[this.pos++]!.value;
      return { node: this.el("mn", null, num), movableLimits: false };
    }
    if (tok.kind === "char" && /[a-zA-Z]/.test(ch)) return { node: this.el("mi", null, ch), movableLimits: false };
    const mapped = ch === "-" ? "\u2212" : ch === "'" ? "\u2032" : ch;
    return { node: this.el("mo", null, mapped), movableLimits: false };
  }
}

// i18n-non-user-facing
export function renderLatexMath(latex: string, displayMode: boolean, keyPrefix = "math"): React.ReactElement {
  const trimmed = latex.trim();
  const baseProps: Record<string, unknown> = {
    key: keyPrefix,
    xmlns: "http://www.w3.org/1998/Math/MathML",
    display: displayMode ? "block" : "inline",
    "aria-label": trimmed,
    "data-testid": displayMode ? "markdown-math-block-formula" : "markdown-math-inline",
    className: displayMode
      ? "text-sm text-text-primary [font-family:math]"
      : "align-baseline text-[1.05em] text-text-primary [font-family:math]",
  };
  if (!trimmed) return React.createElement("math", baseProps);
  try {
    const parser = new LatexParser(tokenizeLatex(trimmed), displayMode, keyPrefix);
    return React.createElement("math", baseProps, ...parser.parseRoot());
  } catch (err: unknown) {
    if (typeof console !== "undefined") {
      console.debug("[orcia:latex-math]", err instanceof Error ? err.message : String(err));
    }
    return React.createElement("math", baseProps, React.createElement("mtext", null, trimmed));
  }
}
