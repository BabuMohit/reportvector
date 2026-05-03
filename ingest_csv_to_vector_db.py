import argparse
import csv
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions


BASE_DIR = Path(__file__).resolve().parent
DB_DIR = BASE_DIR / "chroma_db"
COLLECTION_NAME = "supplier_performance"

REQUIRED_COLUMNS = {
    "vendor_id",
    "vendor_name",
    "total_purchase_orders",
    "total_line_items",
    "delivery_fulfillment_rate",
    "on_time_delivery_rate",
    "avg_days_late",
    "total_po_value",
    "risk_level",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ingest supplier KPI CSV into Chroma vector database."
    )
    parser.add_argument(
        "--csv-path",
        required=True,
        help="Path to exported supplier KPI CSV file.",
    )
    return parser.parse_args()


def parse_float(row: dict, field: str) -> float:
    value = row.get(field, "")
    if value is None or str(value).strip() == "":
        return 0.0
    return float(value)


def parse_int(row: dict, field: str) -> int:
    value = row.get(field, "")
    if value is None or str(value).strip() == "":
        return 0
    return int(float(value))


def to_document_text(row: dict) -> str:
    return (
        f"Supplier performance profile for {row['vendor_name']} "
        f"(vendor id {row['vendor_id']}). "
        f"Total purchase orders: {row['total_purchase_orders']}. "
        f"Total line items: {row['total_line_items']}. "
        f"Delivery fulfillment rate: {row['delivery_fulfillment_rate']} percent. "
        f"On-time delivery rate: {row['on_time_delivery_rate']} percent. "
        f"Average days late: {row['avg_days_late']}. "
        f"Total PO value: {row['total_po_value']}. "
        f"Risk level: {row['risk_level']}."
    )


def main() -> None:
    args = parse_args()
    csv_path = Path(args.csv_path).resolve()
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError("CSV is missing a header row.")
        missing = REQUIRED_COLUMNS - set(reader.fieldnames)
        if missing:
            missing_list = ", ".join(sorted(missing))
            raise ValueError(f"CSV missing required columns: {missing_list}")
        rows = list(reader)

    if not rows:
        raise ValueError("CSV has no data rows to ingest.")

    DB_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(DB_DIR))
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

    for row in rows:
        vendor_id = parse_int(row, "vendor_id")
        vendor_name = str(row.get("vendor_name", "")).strip()
        risk_level = str(row.get("risk_level", "Medium")).strip().title()
        if risk_level not in {"Low", "Medium", "High"}:
            risk_level = "Medium"

        prepared = {
            "vendor_id": vendor_id,
            "vendor_name": vendor_name,
            "total_purchase_orders": parse_int(row, "total_purchase_orders"),
            "total_line_items": parse_int(row, "total_line_items"),
            "delivery_fulfillment_rate": parse_float(row, "delivery_fulfillment_rate"),
            "on_time_delivery_rate": parse_float(row, "on_time_delivery_rate"),
            "avg_days_late": parse_float(row, "avg_days_late"),
            "total_po_value": parse_float(row, "total_po_value"),
            "risk_level": risk_level,
        }

        ids.append(str(vendor_id))
        documents.append(to_document_text(prepared))
        metadatas.append(
            {
                "vendor_id": vendor_id,
                "vendor_name": vendor_name,
                "risk_level": risk_level,
                "on_time_delivery_rate": prepared["on_time_delivery_rate"],
                "delivery_fulfillment_rate": prepared["delivery_fulfillment_rate"],
                "total_po_value": prepared["total_po_value"],
            }
        )

    collection.upsert(ids=ids, documents=documents, metadatas=metadatas)

    print(f"Ingested {len(ids)} supplier rows from CSV.")
    print(f"Collection: {COLLECTION_NAME}")
    print(f"Database path: {DB_DIR}")


if __name__ == "__main__":
    main()
