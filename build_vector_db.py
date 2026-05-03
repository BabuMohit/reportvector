import json
import random
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions


BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "supplier_kpi_sample.json"
DB_DIR = BASE_DIR / "chroma_db"
COLLECTION_NAME = "supplier_performance"


def load_or_generate_suppliers(target_count: int = 100) -> list[dict]:
    """
    Loads sample supplier KPI data from JSON.
    If file has fewer than target_count, generate realistic rows up to target_count.
    """
    with DATA_FILE.open("r", encoding="utf-8") as f:
        suppliers = json.load(f)

    if len(suppliers) >= target_count:
        return suppliers[:target_count]

    random.seed(42)
    existing_ids = {row["vendor_id"] for row in suppliers}
    current_id = 1
    while len(suppliers) < target_count:
        while current_id in existing_ids:
            current_id += 1

        # Create realistic KPI ranges similar to procurement reports.
        fulfillment = round(random.uniform(84.0, 99.5), 2)
        on_time = round(random.uniform(65.0, 97.0), 2)
        avg_days_late = round(random.uniform(-0.5, 4.5), 2)
        total_po_value = round(random.uniform(900000.0, 5200000.0), 2)

        if on_time >= 90 and fulfillment >= 95:
            risk_level = "Low"
        elif on_time < 75 or fulfillment < 88:
            risk_level = "High"
        else:
            risk_level = "Medium"

        suppliers.append(
            {
                "vendor_id": current_id,
                "vendor_name": f"Supplier {current_id:03d}",
                "total_purchase_orders": random.randint(8, 22),
                "total_line_items": random.randint(28, 96),
                "delivery_fulfillment_rate": fulfillment,
                "on_time_delivery_rate": on_time,
                "avg_days_late": avg_days_late,
                "total_po_value": total_po_value,
                "risk_level": risk_level,
            }
        )
        existing_ids.add(current_id)

    return suppliers


def to_document_text(supplier: dict) -> str:
    """
    Converts one supplier KPI record into searchable natural-language text.
    This is what Chroma embeds and uses for semantic similarity.
    """
    return (
        f"Supplier performance profile for {supplier['vendor_name']} "
        f"(vendor id {supplier['vendor_id']}). "
        f"Total purchase orders: {supplier['total_purchase_orders']}. "
        f"Total line items: {supplier['total_line_items']}. "
        f"Delivery fulfillment rate: {supplier['delivery_fulfillment_rate']} percent. "
        f"On-time delivery rate: {supplier['on_time_delivery_rate']} percent. "
        f"Average days late: {supplier['avg_days_late']}. "
        f"Total PO value: {supplier['total_po_value']}. "
        f"Risk level: {supplier['risk_level']}."
    )


def main() -> None:
    suppliers = load_or_generate_suppliers(100)
    DB_DIR.mkdir(parents=True, exist_ok=True)

    # Local persistent Chroma database folder.
    client = chromadb.PersistentClient(path=str(DB_DIR))

    # Free local embedding model (downloads first time).
    embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_fn,
        metadata={"description": "Supplier KPI vectors for semantic search"},
    )

    ids = []
    documents = []
    metadatas = []
    for row in suppliers:
        ids.append(str(row["vendor_id"]))
        documents.append(to_document_text(row))
        metadatas.append(
            {
                "vendor_id": row["vendor_id"],
                "vendor_name": row["vendor_name"],
                "risk_level": row["risk_level"],
                "on_time_delivery_rate": row["on_time_delivery_rate"],
                "delivery_fulfillment_rate": row["delivery_fulfillment_rate"],
                "total_po_value": row["total_po_value"],
            }
        )

    # Upsert allows re-running script without duplicate-key errors.
    collection.upsert(ids=ids, documents=documents, metadatas=metadatas)

    print(f"Loaded {len(ids)} supplier profiles into collection '{COLLECTION_NAME}'.")
    print(f"Database path: {DB_DIR}")


if __name__ == "__main__":
    main()
