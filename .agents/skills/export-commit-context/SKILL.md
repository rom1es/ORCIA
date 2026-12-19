---
name: export-commit-context
description: Export a Git commit's full diff and exact full content of all touched files into two deterministic Markdown artifacts for code review or AI analysis. Trigger when the user asks to export commit context, bundle a commit's diff and full files, or generate review artifacts for a commit.
---

# Export Commit Context

Generate two deterministic, review-ready Markdown artifacts for any Git commit using the repository's zero-dependency Python script.

## Mandatory Delegation Rule

**Never** manually reconstruct a commit's diff or file contents with `git show`, `git diff`, or `read_file`. Always run `scripts/export_commit_context.py` so outputs are exact, complete, binary-safe, and byte-for-byte idempotent.

## Command

Run from the repository root:

```bash
.venv/bin/python scripts/export_commit_context.py [commit] [--out-dir <dir>] [--exclude <glob>]... [--dry-run]
```

### Arguments

- `[commit]`: Commit hash, tag, or ref (default: `HEAD`).
- `--out-dir <dir>`: Output directory (default: `dist/commit-context`).
- `--exclude <glob>`: Repeatable glob pattern to exclude paths (e.g., `--exclude "*.lock" --exclude "pnpm-lock.yaml"`).
- `--dry-run`: Validate the commit and print planned output paths without writing files.

### Examples

```bash
# Export HEAD to dist/commit-context/
.venv/bin/python scripts/export_commit_context.py

# Export a specific commit while excluding lockfiles and generated assets
.venv/bin/python scripts/export_commit_context.py abc1234 --exclude "*.lock" --exclude "pnpm-lock.yaml" --exclude "apps/web/dist/*"

# Preview planned output paths without writing files
.venv/bin/python scripts/export_commit_context.py abc1234 --dry-run
```

## Required Output to Return to the User

After running the script (exit code `0`), report:

1. The resolved commit short hash and full hash.
2. Counts of included and excluded files.
3. Both exact generated artifact paths:
   - `<out-dir>/<short_hash>_diff.md` (commit metadata + full per-file diff)
   - `<out-dir>/<short_hash>_files.md` (commit metadata + full file contents at exact commit state)

If the script exits with status `1`, report the exact `stderr` error message without attempting manual fallback reconstruction.
