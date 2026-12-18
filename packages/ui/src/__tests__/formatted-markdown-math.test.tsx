import fs from "node:fs";
import path from "node:path";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { FormattedMarkdownContent } from "../components/FormattedMarkdownContent";

describe("FormattedMarkdownContent — LaTeX Mathematical Expressions (MathML)", () => {
  it("renders all inline mathematical expressions from the bug report screenshot as MathML symbols", () => {
    const sample = [
      "### 3. Points d'attention techniques & cas d'usage",
      "",
      "- *Croissance exponentielle et dépassement de capacité (overflow)* : La factorielle croît extrêmement vite ($13! > 2^{32}$, $21! > 2^{64}$). Dans des langages à entiers bornés (C, Java, Rust), il faut utiliser des types adaptés (`BigInteger`, `u128`, etc.).",
      "- **Complexité** : Les deux approches ont une complexité temporelle en $O(n)$ multiplications, contre $O(1)$ en espace itératif et $O(n)$ en récursif.",
      "- **Combinatoire & probabilités** : permutations ($n!$), combinaisons ($\\binom{n}{k} = \\frac{n!}{k!(n-k)!}$).",
      "- **Analyse d'algorithmes** : force brute en $O(n!)$.",
      "- **Séries mathématiques** : Taylor (ex. $e^x = \\sum_{n=0}^{\\infty} \\frac{x^n}{n!}$).",
    ].join("\n");

    render(<FormattedMarkdownContent content={sample} testId="math-report" />);
    const root = screen.getByTestId("math-report");
    const mathNodes = root.querySelectorAll("math");
    expect(mathNodes.length).toBe(9);

    // Ensure no raw LaTeX delimiters or command names leak into rendered text
    expect(root.textContent).not.toContain("\\binom");
    expect(root.textContent).not.toContain("\\frac");
    expect(root.textContent).not.toContain("\\sum");
    expect(root.textContent).not.toContain("\\infty");
    expect(root.textContent).not.toContain("$13!");
    expect(root.textContent).not.toContain("$O(n)$");

    // Check MathML structural elements and mathematical Unicode symbols
    expect(root.querySelectorAll("msup").length).toBeGreaterThanOrEqual(4);
    expect(root.querySelectorAll("mfrac").length).toBeGreaterThanOrEqual(3);
    expect(root.querySelectorAll("msubsup").length).toBeGreaterThanOrEqual(1);
    expect(root.querySelector('mfrac[linethickness="0"]')).not.toBeNull();
    expect(root.textContent).toContain("\u2211"); // ∑
    expect(root.textContent).toContain("\u221E"); // ∞
    expect(root.textContent).toContain("\u2212"); // Unicode minus −
  });

  it("renders display math blocks ($$...$$, \\[...\\]), inline \\(...\\), roots, matrices, and Greek/set/arrow symbols", () => {
    const sample = [
      "Formule inline \\(\\alpha \\le \\beta \\in \\mathbb{R} \\to \\gamma\\).",
      "",
      "$$",
      "e^x = \\sum_{n=0}^{\\infty} \\frac{x^n}{n!}",
      "$$",
      "",
      "\\[",
      "\\sqrt[3]{x} + \\begin{pmatrix} a & b \\\\ c & d \\end{pmatrix}",
      "\\]",
    ].join("\n");

    render(<FormattedMarkdownContent content={sample} testId="math-blocks" />);
    const root = screen.getByTestId("math-blocks");
    const displayBlocks = screen.getAllByTestId("markdown-math-block");
    expect(displayBlocks.length).toBe(2);

    const firstBlockMath = displayBlocks[0]!.querySelector("math");
    expect(firstBlockMath?.getAttribute("display")).toBe("block");
    expect(firstBlockMath?.querySelector("munderover")).not.toBeNull();

    const secondBlockMath = displayBlocks[1]!.querySelector("math");
    expect(secondBlockMath?.querySelector("mroot")).not.toBeNull();
    expect(secondBlockMath?.querySelector("mtable")).not.toBeNull();
    expect(secondBlockMath?.querySelectorAll("mtr").length).toBe(2);
    expect(secondBlockMath?.querySelectorAll("mtd").length).toBe(4);

    // Inline \(...\) Greek, relation, set membership, blackboard bold, arrow
    const inlineMath = root.querySelector('[data-testid="markdown-math-inline"]');
    expect(inlineMath?.textContent).toContain("\u03B1"); // α
    expect(inlineMath?.textContent).toContain("\u2264"); // ≤
    expect(inlineMath?.textContent).toContain("\u03B2"); // β
    expect(inlineMath?.textContent).toContain("\u2208"); // ∈
    expect(inlineMath?.textContent).toContain("\u211D"); // ℝ
    expect(inlineMath?.textContent).toContain("\u2192"); // →
    expect(inlineMath?.textContent).toContain("\u03B3"); // γ
  });

  it("preserves currency amounts and escaped dollar signs without creating math elements", () => {
    const sample = "Prices are $50 and $100, range $50-$100, Cost: $19.99, literal \\$x\\$.";
    render(<FormattedMarkdownContent content={sample} testId="math-currency" />);
    const root = screen.getByTestId("math-currency");
    expect(root.querySelectorAll("math").length).toBe(0);
    expect(root.textContent).toContain("$50 and $100");
    expect(root.textContent).toContain("$50-$100");
    expect(root.textContent).toContain("$19.99");
    expect(root.textContent).toContain("$x$");
  });

  it("does not parse math inside inline code or fenced code blocks", () => {
    const sample = [
      "Use `$PATH` and `$HOME` with `\\frac{a}{b}`.",
      "",
      "```bash",
      "echo $HOME $$",
      "printf '\\frac{a}{b}'",
      "```",
    ].join("\n");

    render(<FormattedMarkdownContent content={sample} testId="math-code" />);
    const root = screen.getByTestId("math-code");
    expect(root.querySelectorAll("math").length).toBe(0);
    expect(root.querySelector("pre code")?.textContent).toContain("$HOME $$");
    expect(root.querySelector("pre code")?.textContent).toContain("\\frac{a}{b}");
    expect(root.textContent).toContain("$PATH");
  });

  it("handles asterisks inside math and math nested inside bold/italic emphasis", () => {
    const sample = "Compute $a * b + c * d$ and **Complexité $O(n)$** or *formule $x^2$*.";
    render(<FormattedMarkdownContent content={sample} testId="math-emphasis" />);
    const root = screen.getByTestId("math-emphasis");
    expect(root.querySelectorAll("math").length).toBe(3);
    expect(root.querySelector("strong math")).not.toBeNull();
    expect(root.querySelector("em math")).not.toBeNull();
  });

  it("handles malformed/partial streaming LaTeX and empty delimiters safely without throwing", () => {
    const sample = "Stream: $e^x = \\sum_{n=0}$ $\\frac{a}$ $\\sqrt{x}$ $\\foo$ empty $$$$ $$  $$";
    expect(() => render(<FormattedMarkdownContent content={sample} testId="math-malformed" />)).not.toThrow();
    const root = screen.getByTestId("math-malformed");
    expect(root.textContent).toContain("\\foo");

    expect(() => render(<FormattedMarkdownContent content="" testId="math-empty" />)).not.toThrow();
    expect(screen.getByTestId("math-empty").querySelectorAll("math").length).toBe(0);
  });

  it("contains zero dangerouslySetInnerHTML in markdown and math renderer modules", () => {
    const mdSrc = fs.readFileSync(path.resolve(__dirname, "../components/FormattedMarkdownContent.tsx"), "utf8");
    const mathSrc = fs.readFileSync(path.resolve(__dirname, "../components/latexMathRenderer.ts"), "utf8");
    expect(mdSrc).not.toContain("dangerouslySetInnerHTML");
    expect(mathSrc).not.toContain("dangerouslySetInnerHTML");
  });
});
