"""
RAG (Retrieval-Augmented Generation): retrieve relevant supplier KPI profiles from Chroma,
then synthesize an answer grounded in those snippets.

Modes:
  template  — deterministic summary (works offline; good for learning)
  llm       — optional OpenAI Chat Completions HTTP call using stdlib only (needs API key)

This separates:
  • retrieval (vectors + similarity)
  • generation (paragraph answer; here either template strings or hosted LLM)
"""

from __future__ import annotations

import argparse
import json
import os
import ssl
import urllib.error
import urllib.request

import chromadb
from chromadb.utils import embedding_functions

from kpi_explainer import explain_supplier


DB_DIR = "chroma_db"
COLLECTION_NAME = "supplier_performance"
VALID_RISK_LEVELS = {"Low", "Medium", "High"}


def retrieve(
    query_text: str, top_k: int, risk_level: str | None
) -> tuple[list[str], list[dict], list[float]]:
    client = chromadb.PersistentClient(path=DB_DIR)
    embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )
    collection = client.get_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_fn,
    )
    where_filter: dict[str, str] | None = None
    if risk_level is not None:
        where_filter = {"risk_level": risk_level}
    result = collection.query(query_texts=[query_text], n_results=top_k, where=where_filter)
    return (
        result["documents"][0],
        result["metadatas"][0],
        result["distances"][0],
    )


def build_context_block(documents: list[str], metadatas: list[dict]) -> str:
    blocks: list[str] = []
    for index, (doc, meta) in enumerate(zip(documents, metadatas), start=1):
        vid = meta.get("vendor_id", "?")
        vname = meta.get("vendor_name", "?")
        blocks.append(f"[Evidence {index}] Supplier {vname} (ID {vid})\n{doc.strip()}")
    return "\n\n".join(blocks)


def template_answer(question: str, documents: list[str], metadatas: list[dict], distances: list[float]) -> str:
    lines: list[str] = []
    lines.append(f"Question: {question}")
    lines.append("")
    lines.append(
        "Short answer (grounded only in retrieved supplier profiles below): "
        "These suppliers rank highest by semantic similarity to your question."
    )
    lines.append("")
    for index, meta in enumerate(metadatas, start=1):
        oid = distances[index - 1] if index <= len(distances) else float("nan")
        lines.append(
            f"{index}. {meta.get('vendor_name')} (ID {meta.get('vendor_id')}) "
            f"— risk {meta.get('risk_level')}, "
            f"on-time {meta.get('on_time_delivery_rate')}%, "
            f"fulfillment {meta.get('delivery_fulfillment_rate')}%, "
            f"PO value {meta.get('total_po_value')} "
            f"(similarity distance {oid:.4f}). "
            + explain_supplier(meta)
        )
    lines.append("")
    lines.append("Note for learners: retrieval picked these rows by meaning similarity; KPI text explains thresholds.")
    return "\n".join(lines)


def openai_answer(question: str, context_block: str) -> str:
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Set it to use --mode llm, or use --mode template instead."
        )
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini").strip()
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You answer procurement analysts. Use ONLY the evidence provided. "
                    "If evidence is insufficient, say so. Be concise."
                ),
            },
            {
                "role": "user",
                "content": f"Evidence:\n{context_block}\n\nQuestion:\n{question}",
            },
        ],
        "temperature": 0.2,
        "max_tokens": 700,
    }
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=120, context=ctx) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace") if e.fp else ""
        raise RuntimeError(f"OpenAI HTTP {e.code}: {detail}") from e
    parsed = json.loads(raw)
    return parsed["choices"][0]["message"]["content"].strip()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="RAG demo: retrieve from Chroma, then summarize (template or OpenAI)."
    )
    parser.add_argument("--query", required=True, help="Your question in plain English.")
    parser.add_argument("--top-k", type=int, default=5, help="How many chunks to retrieve (default 5).")
    parser.add_argument(
        "--risk-level",
        default=None,
        help="Optional filter: Low, Medium, High.",
    )
    parser.add_argument(
        "--mode",
        choices=("template", "llm"),
        default="template",
        help="template = offline summary; llm = OpenAI Chat API (needs OPENAI_API_KEY).",
    )
    args = parser.parse_args()
    if args.top_k < 1:
        parser.error("--top-k must be at least 1.")
    if args.risk_level is not None:
        norm = args.risk_level.strip().title()
        if norm not in VALID_RISK_LEVELS:
            parser.error("--risk-level must be one of: Low, Medium, High.")
        args.risk_level = norm
    return args


def main() -> None:
    args = parse_args()
    documents, metas, distances = retrieve(args.query, args.top_k, args.risk_level)
    ctx = build_context_block(documents, metas)

    print("\n=== RAG RETRIEVAL (evidence snippets) ===\n")
    print(ctx)
    print("\n=== RAG ANSWER ===\n")
    if args.mode == "template":
        print(template_answer(args.query, documents, metas, distances))
    else:
        print(openai_answer(args.query, ctx))


if __name__ == "__main__":
    main()
