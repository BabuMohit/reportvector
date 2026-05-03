# Supplier performance: Fusion BI + vector search + RAG (learning project)

This repository is a beginner-friendly **prototype** that mirrors a common enterprise pattern:

| Layer | What it is | Files |
| ----- | ----------- | ----- |
| 1. Raw transactions | Synthetic purchase-order line data | `supplier_orders_sample_setup.sql` |
| 2. KPI aggregation | Supplier-level metrics (risk bands are included in export form) | `supplier_performance_report_query.sql`, `export_supplier_kpi_for_vector.sql` |
| 3. Printable report layout | Fusion-style BI Publisher RTF template | `Supplier_Performance_Fusion.rtf` |
| 4. Semantic search | Embeddings stored in **Chroma** | `build_vector_db.py`, `query_vector_db.py`, `ingest_csv_to_vector_db.py` |
| 5. RAG demo | Retrieve evidence, then summarize (template or optional LLM) | `rag_answer.py`, `kpi_explainer.py` |

For a longer beginner walkthrough (concepts + experiments), see [VECTOR_DB_BEGINNER_GUIDE.md](VECTOR_DB_BEGINNER_GUIDE.md).

---

## Prerequisites

- **Python 3.10+** (this project uses 3.11 in `.venv`; any recent 3.10+ usually works.)
- **Windows PowerShell** (commands below use PowerShell paths.)
- **Oracle SQL client / SQL Developer / similar** — only if you run the `.sql` scripts against a database.

No GitHub CLI (`gh`) is required for the code itself; see [Publishing to GitHub](#publishing-to-github) if you want to upload this repo.

---

## Quick start (offline demo)

Open a terminal in the project folder, then:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Build the local vector store (downloads an embedding model the first time; can take minutes):

```powershell
python .\build_vector_db.py
```

Semantic search (nearest supplier profiles to your question):

```powershell
python .\query_vector_db.py --query "high risk suppliers with poor on-time delivery" --top-k 5
```

RAG-style answer (retrieval + short summary, no API key):

```powershell
python .\rag_answer.py --query "which suppliers look like the worst delivery risk" --mode template --top-k 5
```

Optional: filter by stored risk metadata:

```powershell
python .\query_vector_db.py --query "unreliable delivery" --risk-level High --top-k 5
```

---

## Using real Fusion / Oracle KPI data (CSV path)

1. Run the export SQL in your database tool and save the result as CSV (headers required), e.g. `supplier_kpi_real.csv`.  
   Use: `export_supplier_kpi_for_vector.sql`
2. Ingest into Chroma:

```powershell
python .\ingest_csv_to_vector_db.py --csv-path ".\supplier_kpi_real.csv"
```

3. Run `query_vector_db.py` / `rag_answer.py` as above; results now reflect your exported KPIs.

---

## Optional: LLM answers (OpenAI)

Set an API key in your environment, then run RAG with `--mode llm`:

```powershell
$env:OPENAI_API_KEY = "<your-key>"
python .\rag_answer.py --query "summarize the riskiest suppliers in the evidence" --risk-level High --top-k 5 --mode llm
```

The script uses Python’s standard library HTTP client only; there is no extra `openai` package in `requirements.txt`.

---

## Repository layout (main files)

| File | Role |
| ---- | ---- |
| `requirements.txt` | Python dependencies (`chromadb`, `sentence-transformers`) |
| `supplier_orders_sample_setup.sql` | Creates `supplier_orders` + sample rows (100 suppliers) |
| `supplier_performance_report_query.sql` | KPI query per supplier |
| `export_supplier_kpi_for_vector.sql` | KPI query + `risk_level` for CSV → vector ingest |
| `Supplier_Performance_Fusion.rtf` | BI Publisher RTF layout (PDF-style report) |
| `supplier_kpi_sample.json` | Seed data for `build_vector_db.py` |
| `build_vector_db.py` | Build/refresh Chroma collection `supplier_performance` |
| `ingest_csv_to_vector_db.py` | Load KPI CSV into Chroma |
| `query_vector_db.py` | CLI semantic search over Chroma |
| `rag_answer.py` | RAG demo: retrieve + answer |
| `kpi_explainer.py` | Rule-based KPI explanations shared by query + RAG |
| `VECTOR_DB_BEGINNER_GUIDE.md` | Extended tutorial |
| `pyproject.toml`, `pyrightconfig.json` | Type-checker / venv hints for editors |
| `.vscode/settings.json` | Suggested Python interpreter path |

---

## Publishing to GitHub

This machine does not have the **GitHub CLI** (`gh`), so create the empty repository in the GitHub web UI (or install `gh` and use `gh repo create`), then from this folder:

```powershell
git init
git branch -M main
git add .
git status
git commit -m "Initial commit: supplier KPI demo, Chroma search, and RAG scripts"
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

**Do not commit** local-only folders: `.venv/`, `chroma_db/`, and `__pycache__/` are listed in `.gitignore`.

---

## Important limitations (read this once)

- **Demo data** is synthetic unless you replace it with real exports.
- **Vector search** finds *semantically similar* text, not a substitute for strict SQL filters; combine both in real systems.
- **Risk bands** in SQL are rule-based examples; align thresholds with your organization’s policy.
- **LLM mode** sends evidence + your question to OpenAI when enabled; do not enable it on confidential data without review.

---

## License

No license file is included by default. Add one (e.g. MIT) if you plan to share this repository publicly.
