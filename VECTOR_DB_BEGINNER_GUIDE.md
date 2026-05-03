# Vector DB Beginner Guide (Chroma + Supplier KPI Use Case)

This guide explains exactly what we built, why we built it, and how to run it.

## 1) What we are building

We are building a **semantic search system** for supplier KPI records.

Traditional SQL is exact-match and rule-based.
Vector DB adds meaning-based search so you can ask:

- "Which suppliers are risky and often late?"
- "High value suppliers with weak fulfillment"
- "Best performing vendors for critical orders"

## 2) Why this matters

Your current pipeline already has:

1. Transaction data (`supplier_orders`)
2. KPI query (`supplier_performance_report_query.sql`)
3. Fusion-style report template (`Supplier_Performance_Fusion.rtf`)

Now vector DB adds a fourth capability:

4. Natural-language retrieval over supplier performance profiles.

## 3) Files created

- `requirements.txt`  
  Python packages needed.
- `supplier_kpi_sample.json`  
  Starter sample KPI rows.
- `build_vector_db.py`  
  Builds/loads a Chroma collection for 100 suppliers.
- `query_vector_db.py`  
  Runs semantic search queries.
- `kpi_explainer.py`  
  Shared rule-based KPI explanations (used by query + RAG).
- `rag_answer.py`  
  RAG demo: retrieve from Chroma, then answer (`template` offline or `llm` with OpenAI key).

## 4) Step-by-step setup

## Step A: Create virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Why: Keeps project dependencies isolated from your system Python.

## Step B: Install dependencies

```powershell
pip install -r requirements.txt
```

Why:
- `chromadb` = vector database
- `sentence-transformers` = embedding model that turns text into vectors

## Step C: Build the vector database

```powershell
python .\build_vector_db.py
```

What happens internally:
1. Reads `supplier_kpi_sample.json`
2. If fewer than 100 suppliers are present, script auto-generates realistic rows
3. Converts each supplier row into a text profile
4. Embeds each profile into vectors using `all-MiniLM-L6-v2`
5. Upserts into local persistent Chroma database folder `chroma_db`

## Step D: Run semantic query

```powershell
python .\query_vector_db.py --query "high risk suppliers with poor on-time delivery"
```

What it does:
1. Loads the same embedding model
2. Embeds your query sentence
3. Searches nearest supplier vectors
4. Prints top results with supplier metadata + context

You can also choose number of results:

```powershell
python .\query_vector_db.py --query "high value suppliers with medium risk" --top-k 8
```

You can apply metadata filtering by risk:

```powershell
python .\query_vector_db.py --query "suppliers with delays" --risk-level High --top-k 5
```

## 5) Understanding key concepts in plain language

- **Document**: supplier profile text (one per supplier)
- **Embedding**: numeric representation of text meaning
- **Collection**: container for vectors + metadata in Chroma
- **Distance**: similarity score (lower usually means closer for this setup)
- **Metadata**: structured fields (risk, on-time rate, value) stored with each vector

## 6) Beginner experiments you should try

Run these directly in terminal:

- `python .\query_vector_db.py --query "suppliers with low risk and high on-time delivery" --top-k 5`
- `python .\query_vector_db.py --query "high po value suppliers that are medium risk" --risk-level Medium --top-k 5`
- `python .\query_vector_db.py --query "vendors with poor fulfillment and frequent delays" --risk-level High --top-k 5`

Observe how returned suppliers change.

## 7) Common issues and fixes

- Model download is slow first time  
  This is normal. It downloads embedding model files.
- `ModuleNotFoundError`  
  Ensure virtual env is activated and dependencies installed.
- Empty query results  
  Run `build_vector_db.py` first, then query script.
- Based Pyright says `Import "chromadb" could not be resolved`  
  This usually means your editor is not using the same Python where you installed packages.
  Fix:
  1. Create and activate venv
  2. `pip install -r requirements.txt`
  3. Select interpreter `.\.venv\Scripts\python.exe` (project includes `.vscode/settings.json` to help)
  4. Restart language server / reload window

  The project also includes `pyproject.toml` so Based Pyright looks in `.venv` for installed packages.

## 8) What we can do next

Next learning step (recommended):

1. Export real KPI query output to CSV
2. Ingest real rows instead of generated sample
3. Add metadata filtering (e.g., only `risk_level = High`)
4. Add LLM layer on top for full "ask questions, get explanations" flow (RAG)

## 9) Real data path (Oracle KPI -> CSV -> Chroma)

You now also have:

- `export_supplier_kpi_for_vector.sql`
- `ingest_csv_to_vector_db.py`

### Step 1: Export KPI rows from Oracle

Run:

```sql
@export_supplier_kpi_for_vector.sql
```

Then export query result as CSV file, for example:

- `supplier_kpi_real.csv`

Keep column headers in the CSV.

### Step 2: Ingest CSV into Chroma

```powershell
python .\ingest_csv_to_vector_db.py --csv-path ".\supplier_kpi_real.csv"
```

What this script does:
1. Validates CSV file exists
2. Validates required columns are present
3. Converts each row into a supplier profile text
4. Creates vectors and upserts them into Chroma collection

### Step 3: Query as usual

```powershell
python .\query_vector_db.py --query "high risk suppliers with low fulfillment" --risk-level High --top-k 5
```

### Why this is important

This is the bridge from "demo data" to "real business data":

- Oracle gives trustworthy KPI values
- Chroma gives semantic retrieval on those KPI profiles
- Together, you get explainable procurement insights

## 10) RAG: retrieve then answer

**RAG** means: first **retrieve** the most relevant stored facts (Chroma vectors),  
then **generate** a short narrative answer grounded in those facts.

Offline (no API key):

```powershell
python .\rag_answer.py --query "which high-risk suppliers match unreliable delivery wording" --top-k 5 --mode template
```

Optional hosted LLM (requires `OPENAI_API_KEY`; uses stdlib HTTPS, no extra pip package):

```powershell
$env:OPENAI_API_KEY = "<your-key>"
python .\rag_answer.py --query "summarize the worst performers among retrieved" --risk-level High --top-k 5 --mode llm
```

Why two modes?

- **template**: teaches retrieval + structuring answers without billing or network.
- **llm**: same retrieval, but wording is written by the model — still constrained by pasted evidence inside the prompt.
