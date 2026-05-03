import argparse

import chromadb
from chromadb.utils import embedding_functions

from kpi_explainer import explain_supplier


DB_DIR = "chroma_db"
COLLECTION_NAME = "supplier_performance"
VALID_RISK_LEVELS = {"Low", "Medium", "High"}


def run_query(query_text: str, top_k: int = 5, risk_level: str | None = None) -> None:
    client = chromadb.PersistentClient(path=DB_DIR)
    embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )

    collection = client.get_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_fn,
    )

    where_filter = None
    if risk_level is not None:
        where_filter = {"risk_level": risk_level}

    result = collection.query(query_texts=[query_text], n_results=top_k, where=where_filter)

    print("\nQuery:", query_text)
    print("Top K:", top_k)
    if risk_level:
        print("Risk filter:", risk_level)
    print("-" * 72)
    docs = result["documents"][0]
    metas = result["metadatas"][0]
    distances = result["distances"][0]

    for index, (doc, meta, distance) in enumerate(zip(docs, metas, distances), start=1):
        print(f"Result {index} | Similarity distance: {distance:.4f}")
        print(
            f"  Supplier: {meta['vendor_name']} (ID {meta['vendor_id']}) | "
            f"Risk: {meta['risk_level']} | "
            f"On-time: {meta['on_time_delivery_rate']}% | "
            f"Fulfillment: {meta['delivery_fulfillment_rate']}% | "
            f"PO Value: {meta['total_po_value']}"
        )
        print("  Why this match matters:", explain_supplier(meta))
        print("  Context:", doc)
        print()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Semantic query runner for supplier KPI Chroma vector database."
    )
    parser.add_argument(
        "--query",
        required=True,
        help="Natural-language question, e.g. 'high risk suppliers with poor on-time delivery'",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Number of nearest results to return (default: 5).",
    )
    parser.add_argument(
        "--risk-level",
        default=None,
        help="Optional metadata filter: Low, Medium, or High.",
    )
    args = parser.parse_args()

    if args.top_k < 1:
        parser.error("--top-k must be at least 1.")

    if args.risk_level is not None:
        normalized = args.risk_level.strip().title()
        if normalized not in VALID_RISK_LEVELS:
            parser.error("--risk-level must be one of: Low, Medium, High.")
        args.risk_level = normalized

    return args


if __name__ == "__main__":
    cli_args = parse_args()
    run_query(cli_args.query, top_k=cli_args.top_k, risk_level=cli_args.risk_level)
