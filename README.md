## ScholarRAG — Multimodal Research Paper RAG Pipeline

An AI-powered **Retrieval-Augmented Generation (RAG)** pipeline designed for deep analysis of academic PDF papers. It extracts and indexes **text, tables, and figures** from PDFs into a unified vector database, then answers structured queries from an Excel file — writing answers back automatically.

---

## Features

- **Multi-Modal Extraction** — Text, tables, and figures are cleanly extracted and processed natively.
- **Table-Aware Text Extraction** — Table and figure regions are geometrically masked out from body text to prevent corrupt, misaligned data from poisoning the context.
- **Table Extraction (TATR)** — Uses Microsoft's **Table Transformer v1.1-all** (TATR) computer vision model to detect and accurately parse tables into strict Markdown grids.
- **Table Summarization (Vector Blinding Fix)** — Raw markdown grids are notoriously hard for Dense embeddings to retrieve. Each table is summarized into a dense prose description by an LLM (**Qwen 3.8 27B** by default) before embedding, dramatically improving semantic retrieval recall.
- **Figure OCR** — Text printed inside figures and charts (axis labels, legends, values) is read with **RapidOCR** and indexed together with the figure caption, so charts are searchable by their contents. Figures are not visually described (no colours, shapes or layout).
- **Hybrid Retrieval** — FAISS (Dense) + BM25 (Sparse) are interleaved for lookups, with BM25 getting priority for exact keyword/metric matches (e.g., `mAP@[.5,.95]`).
- **Cross-Encoder Reranking** — Retrieved text and image chunks are reranked using `ms-marco-MiniLM-L-6-v2` before being passed to the LLM.
- **Query-Mode Routing** — Queries are automatically classified as `text`, `table`, `image`, or `hybrid` (analytical) and routed to the optimal retrieval strategy.
- **Auto-Document Routing** — Queries are analyzed by an LLM to automatically detect the intended source document — removing the need for strict hardcoded Source filters.
- **Structured Excel Export** — LLM-generated markdown tables are intercepted and natively parsed into Excel grid cells positioned cleanly below the main prose answer.
- **Bidirectional Image Mapping** — Vector figures are intelligently mapped to their captions regardless of whether the caption is positioned above or below the chart.
- **Cross-Document or Source Filtered Retrieval** — Natively supports searching across multiple PDFs or filtering to a specific paper.

---

## Tech Stack

| Layer | Technology |
|---|---|
| **PDF Parsing** | PyMuPDF (`fitz`) |
| **Embeddings** | `BAAI/bge-base-en-v1.5` (HuggingFace) |
| **Vector Store** | FAISS (persisted locally) |
| **Sparse Retrieval** | BM25 (persisted as `db/bm25_tables.pkl`) |
| **Reranker** | `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| **Table Storage** | SQLite (`db/tables.db`) |
| **Table Extraction OCR** | Microsoft Table Transformer (`microsoft/table-transformer-structure-recognition-v1.1-all`) |
| **LLM — Routing & Answering** | `qwen/qwen3.8-27b` via Groq API (set by `GROQ_MODEL` in `.env`) |
| **LLM — Table Summarization** | Same model by default (override with `GROQ_SMALL_MODEL`) |
| **LLM Config** | `llm_config.py` — one place for model choice, token limits and reasoning-text cleanup |
| **Figure OCR** | RapidOCR (onnxruntime) |
| **Excel I/O** | pandas, openpyxl |

---

## Project Structure

```
ScholarRAG/
├── main.py           # Entry point: index PDFs or run Q&A pipeline
├── extractor.py      # Multi-modal PDF extraction (text, TATR tables, images)
├── indexer.py        # FAISS + BM25 indexing for text, tables (with LLM summaries), image captions
├── retriever.py      # Query routing, hybrid retrieval, reranking and answer generation
├── llm_config.py     # Groq model settings, token caps, strips <think> reasoning text
├── excel_io.py       # Read queries (with optional Source filter) / write answers to Queries.xlsx
├── Queries.xlsx      # Input: Query + optional Source columns; Output: answers written to column B
├── data/
│   ├── papers/             # Place your input PDF files here
│   ├── extracted_tables/   # Auto-generated markdown table files
│   └── extracted_images/   # Auto-generated figure images
├── db/               # Auto-generated (gitignored)
│   ├── faiss_index/        # Persisted FAISS vector index
│   ├── tables.db           # SQLite table store
│   ├── bm25_tables.pkl     # Persisted BM25 retriever for tables
│   └── bm25_text.pkl       # Persisted BM25 retriever for text
└── requirements.txt
```

---

## How It Works

### Indexing Phase (`python main.py index`)

1. For each PDF in `data/papers/`:
   - **Tables** are extracted using the Microsoft Table Transformer (TATR) `v1.1-all` model. Each table is converted to a pristine Markdown file and stored in SQLite. It is then summarized into a dense prose paragraph by the LLM before embedding (summaries are cached in `db/summary_cache.json`).
   - **Images** are extracted (vector figures and raster maps). Each image is mapped to its nearest figure caption, and any text inside the image is read with RapidOCR and appended to it.
   - **Text** is extracted page-by-page. Table and figure bounding boxes are strictly masked out to prevent corrupted extraction.
2. Text chunks, figure captions (with OCR text), and table prose summaries (with the raw markdown grid stored silently as metadata) are all embedded using `BAAI/bge-base-en-v1.5` and indexed into a single FAISS store.
3. A **BM25** sparse index is built globally from the table summaries and persisted to disk.

### Query Phase (`python main.py`)

1. Loads the FAISS index and BM25 retriever.
2. Reads queries from `Queries.xlsx`. The LLM auto-detects the relevant source document based on the question and the registry of indexed papers.
3. The query is **routed** to one of four modes: `text`, `table`, `image`, or `hybrid` (analytical).
4. For **table lookups**, if structured output is requested, the LLM generates both a prose explanation and a Markdown table.
5. For **analytical hybrid queries**, context is truncated accurately at block boundaries, combined with surrounding text chunks, and passed to the LLM (**Qwen 3.8 27B** by default) to generate a highly cohesive, sourced response.
6. Answers are written back iteratively to `Queries.xlsx`. Prose answers go in column B, images are embedded in column C, and generated tables are natively written into Excel cells beneath the answer.

---

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/agastya77/ScholarRAG.git
cd ScholarRAG
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate      # macOS/Linux
# venv\Scripts\activate      # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements-mac.txt
```

`requirements-mac.txt` lists only the packages the code imports (works on macOS, Linux and Windows with Python 3.11+). On macOS you can instead run `bash setup_mac.sh`, which does steps 2–5 for you.

### 4. Add environment variables

Create a `.env` file in the project root:

```
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=qwen/qwen3.8-27b
```

Optional settings (defaults shown):

| Variable | Default | Purpose |
|---|---|---|
| `GROQ_MODEL` | `qwen/qwen3.8-27b` | Model for routing and answering |
| `GROQ_SMALL_MODEL` | same as `GROQ_MODEL` | Model for table summaries during indexing |
| `GROQ_ANSWER_MAX_TOKENS` | `900` | Max output tokens per answer |
| `GROQ_ROUTER_MAX_TOKENS` | `500` | Max output tokens per routing call |
| `GROQ_REASONING_FORMAT` | `hidden` | Hides Qwen's thinking text; set empty if Groq rejects it |

Groq retires models from time to time. If you see `model_not_found`, change `GROQ_MODEL` to a current model from [Groq's models page](https://console.groq.com/docs/models) (e.g. `openai/gpt-oss-120b`) — no code changes needed.

Get your free API key at [console.groq.com](https://console.groq.com).

### 5. Add your PDFs

Place PDF files inside `data/papers/`.

### 6. Run

**Index the PDFs first:**
```bash
python main.py index
```

**Then run the Q&A pipeline against `Queries.xlsx`:**
```bash
python main.py
```

---

## Queries.xlsx Format

Each sheet needs an `Annexures` column and a `Queries` column (singular `Annexure` / `Query` also work). Rows missing either value are skipped. An optional `Source` column restricts a query to one PDF by filename; if it's empty, the LLM picks the source document automatically.

Answers are written to a separate sheet per annexure name: prose in column B, figures embedded in column C, and generated tables placed below the answer cell.

| Annexures | Queries | Source |
|---|---|---|
| Annexure 1 | What is the main contribution of this paper? | 1905.11946v5.pdf |
| Annexure 1 | What datasets were used for evaluation? | |

---

## Notes

- The first run downloads the `BAAI/bge-base-en-v1.5` embedding model, `ms-marco-MiniLM-L-6-v2` reranker, and `microsoft/table-transformer` models. Subsequent runs use the cache.
- Re-running `python main.py index` resets and rebuilds the entire index from scratch (FAISS, SQLite, and BM25).
- The FAISS index, BM25 pickle, and SQLite DB are gitignored — they are runtime artifacts and must be generated locally.
- A delay is inserted between queries during the Q&A phase to respect Groq rate limits.
- On Groq's free tier, Qwen 3.8 27B is limited to about 1,000 output tokens per minute. Each call is capped below that, and per-minute rate-limit errors are retried automatically with 20s / 40s / 60s back-off, so expect roughly a minute per query.
- Table summaries are cached in `db/summary_cache.json`. If summarization failed in an earlier run, delete this file before re-indexing so the summaries are rebuilt.

---

## Author

**Agastya Singal** — [github.com/agastya77](https://github.com/agastya77)
