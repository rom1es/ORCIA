#!/usr/bin/env python3
"""Deterministic audit script detecting French prose in git-tracked Markdown files."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

_FR_CHARS = "àâäçéèêëîïôöùûüÿœæÀÂÄÇÉÈÊËÎÏÔÖÙÛÜŸŒÆ"
_ACCENT_WORD_RE = re.compile(rf"\b[A-Za-z]*[{_FR_CHARS}][A-Za-z{_FR_CHARS}-]*\b")
_FR_ELISION_RE = re.compile(rf"\b(?:l|d|qu|n|c|j)[’'][a-z{_FR_CHARS}]{{2,}}\b", re.IGNORECASE)
_GUILLEMET_RE = re.compile(r"[«»]")
_WORD_RE = re.compile(rf"\b[A-Za-z{_FR_CHARS}]+\b")

_INLINE_CODE_RE = re.compile(r"(?<!`)(`+)(.+?)(?<!`)\1(?!`)")
_MD_LINK_URL_RE = re.compile(r"\]\([^)]+\)")
_URL_RE = re.compile(r"https?://\S+|pack://\S+|file://\S+")
_SLASH_PATH_RE = re.compile(rf"(?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.{_FR_CHARS}-]+")
_BARE_FILE_RE = re.compile(
    rf"\b[A-Za-z0-9_.{_FR_CHARS}-]+\.(?:md|yaml|yml|json|py|ts|tsx|sh|toml)\b"
)
_FENCE_OPEN_RE = re.compile(r"^(`{3,}|~{3,})\s*([A-Za-z0-9_-]*)")
_MERMAID_QUOTED_RE = re.compile(r'"([^"]+)"')
_HASH_COMMENT_RE = re.compile(r"(?:^|\s)#\s+(.+)$")

_IGNORE_LINE_MARKER = "<!-- markdown-english-ignore -->"
_IGNORE_NEXT_MARKER = "<!-- markdown-english-ignore-next-line -->"
_IGNORE_START_MARKER = "<!-- markdown-english-ignore-start -->"
_IGNORE_END_MARKER = "<!-- markdown-english-ignore-end -->"

_STRICT_COMMENT_LANGS: frozenset[str] = frozenset({"bash", "sh", "shell", "zsh", "text", ""})


def _wordset(words: str) -> frozenset[str]:
    return frozenset(words.split())


_EN_LOANWORDS: frozenset[str] = _wordset(
    "attaché café cliché clichés coöperate crème déjà entrée exposé façade fiancé "
    "mêlée naïve protégé résumé rôle soirée soupçon touché vis-à-vis über"
)

_STRONG_FRENCH_WORDS: frozenset[str] = _wordset(
    "afin ainsi alors aucun aucune aussi autre autres aux avant avec ceci cela "
    "celle celles celui ces cette ceux chaque chez comme couche couches dans "
    "depuis depot depots des doit doivent donc donnees dont ecran ecrans encore "
    "enfin ensuite entre equipe equipes etape etapes exigence exigences fichier "
    "fichiers gestion jamais les leur leurs livrable livrables lorsque mais "
    "metier metiers modele modeles moins nos notre outil outils pendant permet "
    "permettent peut peuvent pour projet projets puis puisque quand que qui quoi "
    "regle regles securite selon sont sous sur systeme tandis toujours tous "
    "toute toutes une utilisateur utilisateurs verrou verrous vers voici vos votre"
)

_LIGHT_FRENCH_WORDS: frozenset[str] = frozenset(
    {"au", "avoir", "du", "est", "faire", "fait", "la", "le", "tout", "un"}
)
_FRENCH_STOPWORDS: frozenset[str] = _STRONG_FRENCH_WORDS | _LIGHT_FRENCH_WORDS


@dataclass(frozen=True, slots=True)
class FrenchHit:
    """Single French-prose detection hit inside a scanned Markdown file."""

    path: str
    line: int
    kind: str
    signals: tuple[str, ...]
    excerpt: str


@dataclass(frozen=True, slots=True)
class AuditReport:
    """Aggregated audit result across all inspected Markdown files."""

    files_scanned: int
    excluded_count: int
    hits: tuple[FrenchHit, ...]

    def to_dict(self) -> dict[str, object]:
        """Serialize report into a JSON-compatible dictionary."""
        return {
            "ok": len(self.hits) == 0,
            "files_scanned": self.files_scanned,
            "excluded_count": self.excluded_count,
            "total_hits": len(self.hits),
            "hits": [asdict(h) for h in self.hits],
        }


def _strip_leading_rel_prefix(path_posix: str) -> str:
    """Normalize separators and trim leading `./` or `/` without stripping dotfiles."""
    norm = path_posix.replace("\\", "/")
    while norm.startswith(("./", "/")):
        norm = norm[2:] if norm.startswith("./") else norm[1:]
    return norm


def normalize_rel_path(path: Path, repo_root: Path) -> str:
    """Return a normalized POSIX path relative to `repo_root` when possible."""
    try:
        rel = path.resolve().relative_to(repo_root.resolve()).as_posix()
    except ValueError:
        rel = path.as_posix()
    return _strip_leading_rel_prefix(rel)


def is_excluded_path(path_posix: str) -> bool:
    """Return True if `path_posix` is an i18n French help file or protected TLR index."""
    norm = _strip_leading_rel_prefix(path_posix)
    if "/help/fr/" in f"/{norm}":
        return True
    return norm == "docs/implementation-artifacts/tech-lead-reports/README.md" or norm.endswith(
        "/docs/implementation-artifacts/tech-lead-reports/README.md"
    )


def _git_ls_markdown(repo_root: Path, rel_target: str | None = None) -> list[Path]:
    cmd = ["git", "-C", str(repo_root), "-c", "core.quotepath=false", "ls-files", "--"]
    cmd.append(rel_target if rel_target is not None else "*.md")
    out = subprocess.check_output(cmd, text=True, encoding="utf-8")
    files: list[Path] = []
    for raw in out.splitlines():
        rel = raw.strip()
        if rel.lower().endswith(".md"):
            candidate = repo_root / rel
            if candidate.is_file():
                files.append(candidate)
    return files


def _list_dir_markdown(repo_root: Path, directory: Path) -> list[Path]:
    resolved_root = repo_root.resolve()
    resolved_dir = directory.resolve()
    has_git = (resolved_root / ".git").exists()
    if has_git:
        try:
            rel_dir = resolved_dir.relative_to(resolved_root).as_posix()
            return _git_ls_markdown(resolved_root, "." if rel_dir == "." else rel_dir)
        except (ValueError, subprocess.CalledProcessError):
            pass
    return sorted(p for p in resolved_dir.rglob("*.md") if p.is_file())


def collect_markdown_files(
    repo_root: Path,
    paths: Sequence[str] | None = None,
) -> tuple[list[Path], int]:
    """Collect target Markdown files and count default-excluded paths."""
    resolved_root = repo_root.resolve()
    raw_candidates: list[Path] = []
    if not paths:
        if (resolved_root / ".git").exists():
            raw_candidates = _git_ls_markdown(resolved_root)
        else:
            raw_candidates = sorted(p for p in resolved_root.rglob("*.md") if p.is_file())
    else:
        for raw_path in paths:
            candidate = Path(raw_path)
            target = candidate if candidate.is_absolute() else (resolved_root / candidate)
            if not target.exists():
                raise FileNotFoundError(f"Path not found: {raw_path}")
            if target.is_file():
                if target.suffix.lower() == ".md":
                    raw_candidates.append(target)
            elif target.is_dir():
                raw_candidates.extend(_list_dir_markdown(resolved_root, target))

    seen: set[Path] = set()
    included: list[Path] = []
    excluded_count = 0
    for item in raw_candidates:
        resolved = item.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        rel_posix = normalize_rel_path(resolved, resolved_root)
        if is_excluded_path(rel_posix):
            excluded_count += 1
            continue
        included.append(resolved)

    included.sort(key=lambda p: normalize_rel_path(p, resolved_root))
    return included, excluded_count


def strip_non_prose(line: str) -> str:
    """Strip inline code, markdown link URLs, URIs, slash paths, and known filenames."""
    cleaned = _INLINE_CODE_RE.sub(" ", line)
    cleaned = _MD_LINK_URL_RE.sub("]", cleaned)
    cleaned = _URL_RE.sub(" ", cleaned)
    cleaned = _SLASH_PATH_RE.sub(" ", cleaned)
    return _BARE_FILE_RE.sub(" ", cleaned)


def detect_french_signals(cleaned: str) -> tuple[str, ...]:
    """Return matching French signal tokens if `cleaned` contains French prose."""
    accents = [w for w in _ACCENT_WORD_RE.findall(cleaned) if w.lower() not in _EN_LOANWORDS]
    elisions = _FR_ELISION_RE.findall(cleaned)
    guillemets = _GUILLEMET_RE.findall(cleaned)
    words = [w.lower() for w in _WORD_RE.findall(cleaned)]
    stopwords = [w for w in words if w in _FRENCH_STOPWORDS]
    has_strong = any(w in _STRONG_FRENCH_WORDS for w in stopwords)
    stopword_hit = (len(stopwords) >= 2 and has_strong) or len(stopwords) >= 3
    if not (accents or elisions or guillemets or stopword_hit):
        return ()
    tokens = [*accents[:3], *elisions[:2], *guillemets[:2]]
    if stopword_hit:
        tokens.extend(stopwords[:3])
    return tuple(dict.fromkeys(tokens))


def scan_markdown_text(text: str, rel_path: str, *, strict: bool = False) -> list[FrenchHit]:
    """Scan Markdown content for French prose, honoring inline ignores and `--strict`."""
    hits: list[FrenchHit] = []
    fence_char: str | None = None
    fence_len = 0
    fence_lang = ""
    in_ignore_block = False
    ignore_next = False

    for line_no, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if fence_char is None:
            if _IGNORE_START_MARKER in line:
                in_ignore_block = True
                continue
            if _IGNORE_END_MARKER in line:
                in_ignore_block = False
                continue
            if _IGNORE_NEXT_MARKER in line:
                ignore_next = True
                continue
            skip_line = in_ignore_block or ignore_next or (_IGNORE_LINE_MARKER in line)
            ignore_next = False

            if fence_match := _FENCE_OPEN_RE.match(stripped):
                fence_char = fence_match.group(1)[0]
                fence_len = len(fence_match.group(1))
                fence_lang = fence_match.group(2).lower()
                continue
            if skip_line:
                continue
            if signals := detect_french_signals(strip_non_prose(line)):
                hits.append(FrenchHit(rel_path, line_no, "prose", signals, stripped[:120]))
            continue

        if stripped.startswith(fence_char * fence_len) and not stripped.strip(fence_char).strip():
            fence_char = None
            fence_len = 0
            fence_lang = ""
            continue
        if not strict or in_ignore_block:
            continue

        if fence_lang == "mermaid":
            for q_match in _MERMAID_QUOTED_RE.finditer(line):
                label = q_match.group(1).replace("\\n", " ")
                if signals := detect_french_signals(strip_non_prose(label)):
                    hits.append(FrenchHit(rel_path, line_no, "mermaid", signals, stripped[:120]))
                    break
        elif (
            fence_lang in _STRICT_COMMENT_LANGS
            and (c_match := _HASH_COMMENT_RE.search(line))
            and (signals := detect_french_signals(strip_non_prose(c_match.group(1))))
        ):
            hits.append(FrenchHit(rel_path, line_no, "comment", signals, stripped[:120]))

    return hits


def run_audit(
    repo_root: Path,
    paths: Sequence[str] | None = None,
    *,
    strict: bool = False,
) -> AuditReport:
    """Scan selected Markdown files under `repo_root` and return an `AuditReport`."""
    resolved_root = repo_root.resolve()
    files, excluded_count = collect_markdown_files(resolved_root, paths)
    all_hits: list[FrenchHit] = []
    for file_path in files:
        rel_path = normalize_rel_path(file_path, resolved_root)
        text = file_path.read_text(encoding="utf-8")
        all_hits.extend(scan_markdown_text(text, rel_path, strict=strict))
    return AuditReport(
        files_scanned=len(files),
        excluded_count=excluded_count,
        hits=tuple(all_hits),
    )


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser for Markdown English audit."""
    parser = argparse.ArgumentParser(
        description="Audit git-tracked Markdown files for untranslated French prose.",
    )
    parser.add_argument(
        "--path",
        action="append",
        dest="paths",
        default=None,
        help="File or directory path to audit (repeatable; defaults to all tracked .md files).",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Also inspect Mermaid quoted labels and bash/shell/text # comments inside fences.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
        help="Emit machine-readable JSON audit report on stdout.",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Repository root directory (defaults to project root).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint returning 0 on clean pass, 1 on French hits, or 2 on missing path."""
    args = build_parser().parse_args(argv)
    try:
        report = run_audit(args.repo_root, args.paths, strict=args.strict)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.json_output:
        print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    elif report.hits:
        for hit in report.hits:
            sig = ", ".join(hit.signals)
            print(f"{hit.path}:{hit.line} [{hit.kind}] ({sig}): {hit.excerpt}")
        print(
            f"FAIL: {len(report.hits)} French prose hit(s) across "
            f"{report.files_scanned} scanned file(s) ({report.excluded_count} excluded)."
        )
    else:
        print(
            f"OK: 0 French prose hits across {report.files_scanned} scanned file(s) "
            f"({report.excluded_count} excluded)."
        )
    return 0 if not report.hits else 1


if __name__ == "__main__":
    raise SystemExit(main())
