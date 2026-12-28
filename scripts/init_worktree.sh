#!/usr/bin/env bash
# Idempotently wire a git worktree to .venv proxy shims, .secrets.baseline, and
# optional untracked _bmad/custom/*.user.toml overrides. Never mutates main checkout.
# In BMAD v7.2, _bmad/ is Git-tracked and never symlinked wholesale.
set -euo pipefail
shopt -s nullglob

ROOT="$(git rev-parse --show-toplevel)"
GIT_DIR="$(git rev-parse --path-format=absolute --git-dir)"
GIT_COMMON="$(git rev-parse --path-format=absolute --git-common-dir)"
MAIN_ROOT="$(dirname "$GIT_COMMON")"

link_safe() {
  local src="$1" dst="$2"
  if [[ -L "$dst" ]]; then
    ln -sfn "$src" "$dst"
  elif [[ -e "$dst" ]]; then
    echo "warn: skipping existing non-symlink $dst" >&2
  else
    ln -s "$src" "$dst"
  fi
}

if [[ "$GIT_DIR" == "$GIT_COMMON" ]]; then
  # Main checkout mode: Git-tracked _bmad/ requires no switchover.
  exit 0
fi

resolve_worktree_pythonpath() {
  local root="$1" main_py="$2" py_bin=""
  if [[ -x "$main_py" ]] && "$main_py" -c "import tomllib" >/dev/null 2>&1; then
    py_bin="$main_py"
  elif command -v python3 >/dev/null 2>&1 && python3 -c "import tomllib" >/dev/null 2>&1; then
    py_bin="$(command -v python3)"
  fi
  if [[ -z "$py_bin" || ! -f "$root/pyproject.toml" ]]; then
    printf '%s\n' "$root"
    return 0
  fi
  "$py_bin" - "$root" <<'PY' || printf '%s\n' "$root"
import os, sys, tomllib
from pathlib import Path

root = Path(sys.argv[1]).resolve()
data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
tool = data.get("tool", {})
candidates = []
for entry in tool.get("pytest", {}).get("ini_options", {}).get("pythonpath", []):
    candidates.append((root / str(entry)).resolve())
for entry in tool.get("setuptools", {}).get("packages", {}).get("find", {}).get("where", []):
    candidates.append((root / str(entry)).resolve())
for member in tool.get("uv", {}).get("workspace", {}).get("members", []):
    member_dir = root / str(member)
    src_dir = member_dir / "src"
    if src_dir.is_dir():
        candidates.append(src_dir.resolve())
    elif member_dir.is_dir():
        candidates.append(member_dir.resolve())
candidates.append(root)
seen = []
for c in candidates:
    if c not in seen:
        seen.append(c)
print(os.pathsep.join(str(c) for c in seen))
PY
}

setup_worktree_venv() {
  local main_venv="$MAIN_ROOT/.venv"
  local wt_venv="$ROOT/.venv"
  local marker="$wt_venv/.orcia-worktree-venv"
  [[ -e "$main_venv" ]] || return 0

  if [[ -L "$wt_venv" ]]; then
    rm -f "$wt_venv"
  elif [[ -e "$wt_venv" && ( ! -d "$wt_venv" || ! -f "$marker" ) ]]; then
    echo "warn: skipping existing non-worktree-proxy $wt_venv" >&2
    return 0
  fi

  mkdir -p "$wt_venv/bin"
  : > "$marker"

  local item
  for item in pyvenv.cfg lib lib64 include; do
    [[ -e "$main_venv/$item" ]] && link_safe "$main_venv/$item" "$wt_venv/$item"
  done

  local wt_pp_file="$wt_venv/_worktree_pythonpath"
  resolve_worktree_pythonpath "$ROOT" "$main_venv/bin/python" > "$wt_pp_file"

  local shim_tools="python python3 pytest alembic lint-imports coverage diff-cover uvicorn dramatiq mutmut mypy"
  if [[ -d "$main_venv/bin" ]]; then
    local entry name
    for entry in "$main_venv/bin/"*; do
      name="$(basename "$entry")"
      case " $shim_tools " in
        *" $name "*) continue ;;
      esac
      link_safe "$entry" "$wt_venv/bin/$name"
    done
  fi

  local tool target
  for tool in $shim_tools; do
    target="$main_venv/bin/$tool"
    [[ -e "$target" ]] || continue
    rm -f "$wt_venv/bin/$tool"
    cat > "$wt_venv/bin/$tool" <<SHIM
#!/bin/sh
set -eu
WT_PP_FILE="$wt_pp_file"
if [ -f "\$WT_PP_FILE" ]; then
  WT_PP="\$(cat "\$WT_PP_FILE")"
  if [ -n "\$WT_PP" ]; then
    case "\${PYTHONPATH:-}" in
      "\$WT_PP"|"\$WT_PP":*) ;;
      "") export PYTHONPATH="\$WT_PP" ;;
      *) export PYTHONPATH="\$WT_PP:\$PYTHONPATH" ;;
    esac
  fi
fi
exec "$target" "\$@"
SHIM
    chmod +x "$wt_venv/bin/$tool"
  done
}

setup_worktree_node_modules() {
  [[ -f "$ROOT/package.json" && -f "$ROOT/pnpm-lock.yaml" ]] || return 0
  if [[ -e "$ROOT/node_modules" || -L "$ROOT/node_modules" ]]; then
    return 0
  fi
  if ! command -v pnpm >/dev/null 2>&1; then
    echo "warn: pnpm not found; skipping node_modules bootstrap" >&2
    return 0
  fi
  if ! (cd "$ROOT" && pnpm install --frozen-lockfile --offline); then
    echo "warn: offline pnpm install failed; continuing without node_modules" >&2
  fi
}

# Worktree mode (read-only wrt MAIN_ROOT)
setup_worktree_venv
setup_worktree_node_modules
[[ -e "$MAIN_ROOT/.secrets.baseline" ]] && link_safe "$MAIN_ROOT/.secrets.baseline" "$ROOT/.secrets.baseline"

# Optional: symlink untracked personal *.user.toml overrides if absent in worktree
if [[ -d "$MAIN_ROOT/_bmad/custom" && -d "$ROOT/_bmad/custom" && ! -L "$ROOT/_bmad/custom" ]]; then
  for uf in "$MAIN_ROOT/_bmad/custom/"*.user.toml; do
    link_safe "$uf" "$ROOT/_bmad/custom/$(basename "$uf")"
  done
fi
