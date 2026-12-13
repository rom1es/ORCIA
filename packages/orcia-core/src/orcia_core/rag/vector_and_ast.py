"""Contextual Header, Cosine Similarity & AST Symbol Chunker (`AD-8`, `AD-24.11`).

Zero framework imports (`fastapi`, `sqlalchemy`, `dramatiq`, `redis`, `litellm`).
"""

from __future__ import annotations

import ast
import hashlib

from orcia_core.rag._rag_locales import get_rag_locale_bundle
from orcia_core.rag.models import CodeGraphEdgeEntity, KbChunkEntity
from orcia_kernel.ids import new_uuid7_str

EMBEDDING_DIM: int = 1024


def datasource_key_tag(datasource_id: str) -> str:
    """Return deterministic 8-hex tag disambiguating keys per datasource_id."""
    return hashlib.sha256((datasource_id or "").encode("utf-8")).hexdigest()[:8]


def normalize_git_repo_uri_for_source_uri(repo_uri: str) -> str:
    """Normalize a Git repository URI for `kb_documents.source_uri` (strip `/` and `.git`)."""
    cleaned = (repo_uri or "").strip().rstrip("/")
    if cleaned.endswith(".git"):
        cleaned = cleaned[:-4].rstrip("/")
    return cleaned


def bounded_rag_key(
    readable: str, unique_seed: str, *, max_len: int = 128, tail_tag: str = ""
) -> str:
    """Build a deterministic collision-free RAG key capped at `max_len` characters."""
    digest = hashlib.sha256(unique_seed.encode("utf-8")).hexdigest()[:12]
    suffix = f"-{tail_tag}-{digest}" if tail_tag else f"-{digest}"
    prefix_budget = max(1, max_len - len(suffix))
    return f"{readable[:prefix_budget]}{suffix}"


def cosine_similarity(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    """Compute dot-product cosine similarity on normalized vectors."""
    return sum(x * y for x, y in zip(a, b, strict=False))


def build_contextual_header(
    *,
    datasource_alias: str,
    hierarchy_path: str,
    title: str,
    ontology_concepts: tuple[str, ...] = (),
    locale: str = "fr",
) -> str:
    """Format `[Source Alias : Space/Project > Parent > Title | Ontology Concepts]` (`AD-8`)."""
    default_label = get_rag_locale_bundle(locale).default_concept_label
    concepts_str = ", ".join(ontology_concepts) if ontology_concepts else default_label
    return f"[{datasource_alias} : {hierarchy_path} > {title} | {concepts_str}]"


def chunk_ast_symbol(
    *,
    node: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef,
    qualname: str,
    doc_id: str,
    doc_key: str,
    workspace_id: str,
    datasource_alias: str,
    repo_uri: str,
    file_path: str,
    lines: list[str],
    concept_map: dict[str, str],
    datasource_id: str = "",
) -> tuple[KbChunkEntity, list[CodeGraphEdgeEntity]]:
    """Extract a syntactic AST symbol chunk and its Code Property Graph edges."""
    start = max(0, node.lineno - 1)
    end = getattr(node, "end_lineno", node.lineno)
    symbol_src = "\n".join(lines[start:end])
    concept = concept_map.get(qualname) or concept_map.get(node.name)
    header = build_contextual_header(
        datasource_alias=datasource_alias,
        hierarchy_path=file_path,
        title=qualname,
        ontology_concepts=(concept,) if concept else (),
    )
    ds_tag = datasource_key_tag(datasource_id)
    chunk_key = bounded_rag_key(
        f"{doc_key}-ast-{qualname}",
        f"git-ast-chunk|{workspace_id}|{datasource_id}|{file_path}|{qualname}",
    )
    chunk = KbChunkEntity(
        id=new_uuid7_str(),
        chunk_key=chunk_key,
        document_id=doc_id,
        workspace_id=workspace_id,
        datasource_alias=datasource_alias,
        parent_chunk_id=None,
        chunk_role="AST_SYMBOL",
        contextual_header=header,
        content_text=symbol_src,
        token_count=max(150, min(800, len(symbol_src.split()) + 150)),
        embedding=None,
        embedding_model_id=None,
        embedding_generated_at=None,
    )
    edge_prefix = f"edge-{datasource_alias}-{file_path}-"
    edges: list[CodeGraphEdgeEntity] = [
        CodeGraphEdgeEntity(
            id=new_uuid7_str(),
            edge_key=bounded_rag_key(
                f"{edge_prefix}def-{qualname}",
                f"git-edge|{workspace_id}|{datasource_id}|{file_path}|def|{qualname}",
                tail_tag=ds_tag,
            ),
            workspace_id=workspace_id,
            source_repo_uri=repo_uri,
            source_symbol=file_path,
            target_repo_uri=repo_uri,
            target_symbol=qualname,
            edge_type="DEFINES",
        )
    ]
    if concept:
        edges.append(
            CodeGraphEdgeEntity(
                id=new_uuid7_str(),
                edge_key=bounded_rag_key(
                    f"{edge_prefix}concept-{qualname}-{concept}",
                    f"git-edge|{workspace_id}|{datasource_id}|{file_path}|concept|{qualname}|{concept}",
                    tail_tag=ds_tag,
                ),
                workspace_id=workspace_id,
                source_repo_uri=repo_uri,
                source_symbol=qualname,
                target_repo_uri="orcia://ontology",
                target_symbol=concept,
                edge_type="IMPLEMENTS_CONCEPT",
            )
        )
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name):
            called = sub.func.id
            col = getattr(sub, "col_offset", 0)
            detail = f"{qualname}-{called}-{sub.lineno}-{col}"
            edges.append(
                CodeGraphEdgeEntity(
                    id=new_uuid7_str(),
                    edge_key=bounded_rag_key(
                        f"{edge_prefix}call-{detail}",
                        f"git-edge|{workspace_id}|{datasource_id}|{file_path}|call|{detail}",
                        tail_tag=ds_tag,
                    ),
                    workspace_id=workspace_id,
                    source_repo_uri=repo_uri,
                    source_symbol=qualname,
                    target_repo_uri=repo_uri,
                    target_symbol=called,
                    edge_type="TESTED_BY" if node.name.startswith("test_") else "CALLS",
                )
            )
    return chunk, edges
