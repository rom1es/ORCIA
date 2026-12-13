"""Regime 2: Syntactic AST symbol chunking & Code Property Graph helper (`AD-8`)."""

from __future__ import annotations

import ast
import hashlib

from orcia_core.rag.models import CodeGraphEdgeEntity, KbChunkEntity, KbDocumentEntity
from orcia_core.rag.vector_and_ast import (
    bounded_rag_key,
    build_contextual_header,
    datasource_key_tag,
    normalize_git_repo_uri_for_source_uri,
)
from orcia_core.rag.vector_and_ast import chunk_ast_symbol as _chunk_ast_symbol
from orcia_kernel.ids import new_uuid7_str


def index_git_ast_and_code_graph_impl(
    *,
    workspace_id: str,
    datasource_id: str,
    datasource_alias: str,
    repo_uri: str,
    file_path: str,
    python_source: str,
    commit_sha: str,
    implements_concepts: dict[str, str] | None = None,
) -> tuple[KbDocumentEntity, tuple[KbChunkEntity, ...], tuple[CodeGraphEdgeEntity, ...]]:
    """Regime 2: Syntactic AST symbol chunking (`150-800` tokens) + Code Property Graph."""
    doc_id = new_uuid7_str()
    ds_tag = datasource_key_tag(datasource_id)
    doc_key = bounded_rag_key(
        f"doc-git-{ds_tag}-{datasource_alias}-{file_path.replace('/', '-')}",
        f"git-ast|{workspace_id}|{datasource_id}|{datasource_alias}|{file_path}",
    )
    normalized_repo = normalize_git_repo_uri_for_source_uri(repo_uri)
    sha256_hex = hashlib.sha256(f"{commit_sha}:{python_source}".encode()).hexdigest()
    doc = KbDocumentEntity(
        id=doc_id,
        doc_key=doc_key,
        workspace_id=workspace_id,
        datasource_id=datasource_id,
        datasource_alias=datasource_alias,
        source_uri=f"{normalized_repo}/blob/{commit_sha}/{file_path}",
        source_scheme="git",
        indexing_regime="CODE_AST_GRAPH",
        title=file_path,
        revision_tag=commit_sha,
        content_sha256=sha256_hex,
    )
    concept_map = implements_concepts or {}
    try:
        tree = ast.parse(python_source)
    except SyntaxError:
        header = build_contextual_header(
            datasource_alias=datasource_alias, hierarchy_path=file_path, title=file_path
        )
        fallback = KbChunkEntity(
            id=new_uuid7_str(),
            chunk_key=bounded_rag_key(
                f"{doc.doc_key}-ast-module",
                f"git-ast-chunk|{workspace_id}|{datasource_id}|{file_path}|__module__",
            ),
            document_id=doc_id,
            workspace_id=workspace_id,
            datasource_alias=datasource_alias,
            parent_chunk_id=None,
            chunk_role="AST_SYMBOL",
            contextual_header=header,
            content_text=python_source,
            token_count=max(150, min(800, len(python_source.split()) + 150)),
            embedding=None,
            embedding_model_id=None,
            embedding_generated_at=None,
        )
        return doc, (fallback,), ()

    lines = python_source.splitlines()
    chunks: list[KbChunkEntity] = []
    edges: list[CodeGraphEdgeEntity] = []
    edge_prefix = f"edge-{datasource_alias}-{file_path}-"

    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                edges.append(
                    CodeGraphEdgeEntity(
                        id=new_uuid7_str(),
                        edge_key=bounded_rag_key(
                            f"{edge_prefix}import-{alias.name}",
                            f"git-edge|{workspace_id}|{datasource_id}|{file_path}|import|{alias.name}",
                            tail_tag=ds_tag,
                        ),
                        workspace_id=workspace_id,
                        source_repo_uri=repo_uri,
                        source_symbol=file_path,
                        target_repo_uri=repo_uri,
                        target_symbol=alias.name,
                        edge_type="IMPORTS",
                    )
                )
        elif isinstance(node, ast.ImportFrom):
            base_mod = node.module or ""
            targets = [f"{base_mod}.{a.name}".strip(".") for a in node.names] or [base_mod]
            for mod_name in targets:
                edges.append(
                    CodeGraphEdgeEntity(
                        id=new_uuid7_str(),
                        edge_key=bounded_rag_key(
                            f"{edge_prefix}import-{mod_name}",
                            f"git-edge|{workspace_id}|{datasource_id}|{file_path}|import|{mod_name}",
                            tail_tag=ds_tag,
                        ),
                        workspace_id=workspace_id,
                        source_repo_uri=repo_uri,
                        source_symbol=file_path,
                        target_repo_uri=repo_uri,
                        target_symbol=mod_name,
                        edge_type="IMPORTS",
                    )
                )
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            c_chunk, c_edges = _chunk_ast_symbol(
                node=node,
                qualname=node.name,
                doc_id=doc_id,
                doc_key=doc.doc_key,
                workspace_id=workspace_id,
                datasource_alias=datasource_alias,
                repo_uri=repo_uri,
                file_path=file_path,
                lines=lines,
                concept_map=concept_map,
                datasource_id=datasource_id,
            )
            chunks.append(c_chunk)
            edges.extend(c_edges)
            if isinstance(node, ast.ClassDef):
                for sub in node.body:
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        m_chunk, m_edges = _chunk_ast_symbol(
                            node=sub,
                            qualname=f"{node.name}.{sub.name}",
                            doc_id=doc_id,
                            doc_key=doc.doc_key,
                            workspace_id=workspace_id,
                            datasource_alias=datasource_alias,
                            repo_uri=repo_uri,
                            file_path=file_path,
                            lines=lines,
                            concept_map=concept_map,
                            datasource_id=datasource_id,
                        )
                        chunks.append(m_chunk)
                        edges.extend(m_edges)
    deduped_edges: list[CodeGraphEdgeEntity] = []
    seen_edge_keys: set[str] = set()
    for edge in edges:
        if edge.edge_key not in seen_edge_keys:
            seen_edge_keys.add(edge.edge_key)
            deduped_edges.append(edge)
    return doc, tuple(chunks), tuple(deduped_edges)
