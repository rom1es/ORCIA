"""Confined Git repository Markdown/AST walker and embedder (`REQ-06`, `REQ-07`)."""

from __future__ import annotations

import hashlib
import os
import re
from collections.abc import Sequence
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncEngine

from orcia_connectors.git_probe import _scrub_secrets
from orcia_core.observability.logging import get_logger
from orcia_core.ports.embedding import EmbeddingPort
from orcia_core.rag._git_ast_indexer import index_git_ast_and_code_graph_impl
from orcia_core.rag._internal.sql_git_rag_prune import (
    GitDocumentBundle,
    GitRagSyncSummary,
    sync_git_repository_bundles_pg18,
)
from orcia_core.rag.models import KbChunkEntity, KbDocumentEntity
from orcia_core.rag.vector_and_ast import (
    bounded_rag_key,
    build_contextual_header,
    datasource_key_tag,
    normalize_git_repo_uri_for_source_uri,
)
from orcia_kernel.ids import new_uuid7_str

logger = get_logger("orcia.worker.git_repo_rag_indexer")

MAX_FILE_BYTES = 256 * 1024
MAX_MD_FILES = 200
MAX_PY_FILES = 500
MAX_MD_SECTION_CHARS = 1800
EMBED_BATCH_SIZE = 32

SKIP_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        "node_modules",
        ".venv",
        "venv",
        "__pycache__",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        "dist",
        "build",
        ".tox",
        ".eggs",
        ".next",
        ".turbo",
    }
)

_HEADING_SPLIT_RE = re.compile(r"(?m)^(?=#{1,6}\s)")
_H1_RE = re.compile(r"(?m)^#\s+(.+?)\s*$")


def _subdivide_section(section: str, max_chars: int = MAX_MD_SECTION_CHARS) -> list[str]:
    clean = section.strip()
    if not clean:
        return []
    if len(clean) <= max_chars:
        return [clean]
    parts: list[str] = []
    buf: list[str] = []
    buf_len = 0
    for para in clean.split("\n\n"):
        p = para.strip()
        if not p:
            continue
        if len(p) > max_chars:
            if buf:
                parts.append("\n\n".join(buf))
                buf, buf_len = [], 0
            for idx in range(0, len(p), max_chars):
                parts.append(p[idx : idx + max_chars])
            continue
        added = len(p) + (2 if buf else 0)
        if buf_len + added > max_chars and buf:
            parts.append("\n\n".join(buf))
            buf, buf_len = [p], len(p)
        else:
            buf.append(p)
            buf_len += added
    if buf:
        parts.append("\n\n".join(buf))
    return parts


def split_markdown_sections(markdown_text: str) -> tuple[str, tuple[str, ...]]:
    """Extract document title and bounded Markdown sections for `DOC_PARENT_CHILD`."""
    h1_match = _H1_RE.search(markdown_text)
    title = h1_match.group(1).strip() if h1_match else ""
    sections: list[str] = []
    for raw_sec in _HEADING_SPLIT_RE.split(markdown_text):
        sections.extend(_subdivide_section(raw_sec))
    if not sections and markdown_text.strip():
        sections = [markdown_text.strip()[:MAX_MD_SECTION_CHARS]]
    return title, tuple(sections)


def build_markdown_parent_child_bundle(
    *,
    workspace_id: str,
    datasource_id: str,
    datasource_alias: str,
    repo_uri: str,
    rel_path: str,
    markdown_text: str,
    commit_sha: str,
) -> GitDocumentBundle:
    """Build a `DOC_PARENT_CHILD` bundle for a repository Markdown file."""
    doc_id = new_uuid7_str()
    ds_tag = datasource_key_tag(datasource_id)
    doc_key = bounded_rag_key(
        f"doc-git-md-{ds_tag}-{datasource_alias}-{rel_path.replace('/', '-')}",
        f"git-md|{workspace_id}|{datasource_id}|{datasource_alias}|{rel_path}",
    )
    extracted_title, sections = split_markdown_sections(markdown_text)
    doc_title = extracted_title or rel_path
    normalized_repo = normalize_git_repo_uri_for_source_uri(repo_uri)
    sha256_hex = hashlib.sha256(f"{commit_sha}:{markdown_text}".encode()).hexdigest()
    doc = KbDocumentEntity(
        id=doc_id,
        doc_key=doc_key,
        workspace_id=workspace_id,
        datasource_id=datasource_id,
        datasource_alias=datasource_alias,
        source_uri=f"{normalized_repo}/blob/{commit_sha}/{rel_path}",
        source_scheme="git",
        indexing_regime="DOC_PARENT_CHILD",
        title=doc_title[:255],
        revision_tag=commit_sha,
        content_sha256=sha256_hex,
    )
    header = build_contextual_header(
        datasource_alias=datasource_alias, hierarchy_path=rel_path, title=doc_title
    )
    parent_id = new_uuid7_str()
    parent_chunk = KbChunkEntity(
        id=parent_id,
        chunk_key=bounded_rag_key(
            f"{doc_key}-parent", f"git-md-parent|{workspace_id}|{datasource_id}|{rel_path}"
        ),
        document_id=doc_id,
        workspace_id=workspace_id,
        datasource_alias=datasource_alias,
        parent_chunk_id=None,
        chunk_role="PARENT",
        contextual_header=header,
        content_text=markdown_text,
        token_count=max(1, len(markdown_text.split())),
        embedding=None,
    )
    children = tuple(
        KbChunkEntity(
            id=new_uuid7_str(),
            chunk_key=bounded_rag_key(
                f"{doc_key}-child-{idx}",
                f"git-md-child|{workspace_id}|{datasource_id}|{rel_path}|{idx}",
            ),
            document_id=doc_id,
            workspace_id=workspace_id,
            datasource_alias=datasource_alias,
            parent_chunk_id=parent_id,
            chunk_role="CHILD",
            contextual_header=header,
            content_text=section,
            token_count=max(1, len(section.split())),
            embedding=None,
        )
        for idx, section in enumerate(sections, start=1)
    )
    return GitDocumentBundle(document=doc, chunks=(parent_chunk, *children), code_edges=())


def _collect_repo_bundles(
    *,
    repo_dir: Path,
    workspace_id: str,
    datasource_id: str,
    datasource_alias: str,
    repo_uri: str,
    commit_sha: str,
) -> list[GitDocumentBundle]:
    repo_root = repo_dir.resolve()
    bundles: list[GitDocumentBundle] = []
    md_count = py_count = 0
    for root_str, dir_names, file_names in os.walk(repo_root, topdown=True, followlinks=False):
        root_path = Path(root_str)
        dir_names[:] = sorted(
            d for d in dir_names if d not in SKIP_DIRS and not (root_path / d).is_symlink()
        )
        for fname in sorted(file_names):
            fpath = root_path / fname
            if fpath.is_symlink() or not fpath.resolve().is_relative_to(repo_root):
                continue
            suffix = fpath.suffix.lower()
            is_md = suffix in (".md", ".markdown")
            is_py = suffix == ".py"
            if not (is_md or is_py):
                continue
            if (is_md and md_count >= MAX_MD_FILES) or (is_py and py_count >= MAX_PY_FILES):
                continue
            try:
                size = fpath.stat().st_size
                if size == 0 or size > MAX_FILE_BYTES:
                    continue
                raw = fpath.read_bytes()
            except OSError:
                continue
            if b"\x00" in raw:
                continue
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                continue
            if not text.strip():
                continue
            rel_path = fpath.relative_to(repo_root).as_posix()
            if is_md:
                md_count += 1
                bundles.append(
                    build_markdown_parent_child_bundle(
                        workspace_id=workspace_id,
                        datasource_id=datasource_id,
                        datasource_alias=datasource_alias,
                        repo_uri=repo_uri,
                        rel_path=rel_path,
                        markdown_text=text,
                        commit_sha=commit_sha,
                    )
                )
            else:
                py_count += 1
                doc, chunks, edges = index_git_ast_and_code_graph_impl(
                    workspace_id=workspace_id,
                    datasource_id=datasource_id,
                    datasource_alias=datasource_alias,
                    repo_uri=repo_uri,
                    file_path=rel_path,
                    python_source=text,
                    commit_sha=commit_sha,
                )
                bundles.append(GitDocumentBundle(document=doc, chunks=chunks, code_edges=edges))
    return bundles


async def _embed_doc_children_async(
    bundles: list[GitDocumentBundle],
    *,
    embedding_port: EmbeddingPort | None,
    embedding_model_id: str | None,
    secrets: Sequence[str],
) -> list[GitDocumentBundle]:
    if embedding_port is None or not bundles:
        return bundles
    targets = [
        (b_idx, c_idx, chunk)
        for b_idx, bundle in enumerate(bundles)
        if bundle.document.indexing_regime == "DOC_PARENT_CHILD"
        for c_idx, chunk in enumerate(bundle.chunks)
        if chunk.chunk_role == "CHILD"
    ]
    if not targets:
        return bundles
    vectors: list[Sequence[float]] = []
    try:
        for start in range(0, len(targets), EMBED_BATCH_SIZE):
            batch = targets[start : start + EMBED_BATCH_SIZE]
            texts = [f"{item[2].contextual_header}\n{item[2].content_text}" for item in batch]
            vectors.extend(await embedding_port.embed_texts(texts))
    except Exception as exc:
        logger.warning(
            "Embedding failed during Git doc indexing; persisting NULL vectors: %s",
            _scrub_secrets(str(exc), secrets),
        )
        return bundles
    if len(vectors) != len(targets):
        logger.warning(
            "Embedding count mismatch (%d != %d); persisting NULL vectors",
            len(vectors),
            len(targets),
        )
        return bundles
    now_iso = datetime.now(UTC).isoformat()
    chunk_lists = [list(b.chunks) for b in bundles]
    for (b_idx, c_idx, chunk), vec in zip(targets, vectors, strict=True):
        chunk_lists[b_idx][c_idx] = replace(
            chunk,
            embedding=tuple(float(v) for v in vec),
            embedding_model_id=embedding_model_id,
            embedding_generated_at=now_iso,
        )
    return [
        GitDocumentBundle(
            document=b.document, chunks=tuple(chunk_lists[idx]), code_edges=b.code_edges
        )
        for idx, b in enumerate(bundles)
    ]


async def index_checked_out_repository_async(
    *,
    engine: object,
    repo_dir: Path,
    workspace_id: str,
    datasource_id: str,
    datasource_alias: str,
    repo_uri: str,
    commit_sha: str,
    embedding_port: EmbeddingPort | None = None,
    embedding_model_id: str | None = None,
    secrets: Sequence[str] = (),
) -> GitRagSyncSummary | None:
    """Extract Markdown/AST bundles from `repo_dir`, optionally embed, and sync to PG18."""
    bundles = _collect_repo_bundles(
        repo_dir=repo_dir,
        workspace_id=workspace_id,
        datasource_id=datasource_id,
        datasource_alias=datasource_alias,
        repo_uri=repo_uri,
        commit_sha=commit_sha,
    )
    bundles = await _embed_doc_children_async(
        bundles,
        embedding_port=embedding_port,
        embedding_model_id=embedding_model_id,
        secrets=secrets,
    )
    if not isinstance(engine, AsyncEngine):
        return None
    return await sync_git_repository_bundles_pg18(
        engine,
        workspace_id=workspace_id,
        datasource_id=datasource_id,
        repo_uri=repo_uri,
        bundles=bundles,
        embedding_model_id=embedding_model_id,
    )
