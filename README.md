# Enterprise RAG Assistant

A retrieval-augmented generation (RAG) service that answers questions from an organisation's own documents (PDF, DOCX) and shows which passages each answer came from.

## Status

The project is at the scaffolding stage. What exists today:

- A FastAPI app with a `GET /health` endpoint
- Environment-based settings (`app/core/config.py`)
- One passing-path test for the health endpoint

The pipeline layers described below are the planned design. Their packages exist under `app/` but are still empty.

## Architecture

A document flows left to right once, at ingestion time. A question enters at retrieval and reuses the same embedding model to search what was stored.

```mermaid
flowchart LR
    D[Documents<br/>PDF, DOCX] --> I[Ingestion]
    I --> C[Chunking]
    C --> E[Embeddings]
    E --> P[(PostgreSQL<br/>+ pgvector)]
    Q[User question] --> R[Retrieval<br/>+ Guardrails]
    P --> R
    R --> A[Answer<br/>with sources]
    R -.-> O[Evaluation /<br/>Observability]
    I -.-> O
```

### Why each layer exists

#### 1. Ingestion (`app/ingestion`)

**What it does:** reads raw files and turns them into clean text plus metadata (file name, page number, section).

**Why it exists:** a language model cannot read a PDF or DOCX file, and every format hides its text differently. Isolating the parsing here means the rest of the pipeline only ever sees plain text, and adding a new file type touches one package. The metadata captured at this step is what later makes source citations possible; it cannot be recovered afterwards.

#### 2. Chunking (`app/chunking`)

**What it does:** splits each document into small, overlapping passages.

**Why it exists:** whole documents are too large to embed meaningfully or to fit in a prompt, and a single vector for a 50-page document averages away its meaning. Small passages give precise search hits and keep prompts short and cheap. Chunk size is a trade-off: too small and a passage loses its context, too large and the relevant sentence is buried in noise. Overlap stops an answer from being cut in half at a chunk boundary.

#### 3. Embeddings (`app/embeddings`)

**What it does:** converts each chunk into a vector of numbers that represents its meaning.

**Why it exists:** keyword search fails when the question and the document use different words ("holiday allowance" versus "annual leave"). Vectors place texts with similar meaning close together, so search works on meaning instead of exact wording. This layer sits behind one interface so the embedding model can be swapped without touching the layers around it. The same model must embed both the documents and the questions, otherwise the two sets of vectors are not comparable.

#### 4. PostgreSQL + pgvector (`app/database`)

**What it does:** stores chunks, their metadata and their vectors, and runs nearest-neighbour search over the vectors.

**Why it exists:** vectors need a store that can search by similarity. Using pgvector inside PostgreSQL, instead of a separate vector database, keeps text, metadata and vectors in one system. That gives:

- one query that combines similarity search with ordinary filters (by document, department or access level),
- transactions, so a chunk and its vector are never out of step,
- one database to run, back up and secure.

#### 5. Retrieval + Guardrails (`app/retrieval`)

**What it does:** embeds the user's question, fetches the closest chunks, and decides whether they are good enough to answer from.

**Why it exists:** retrieval is what grounds the answer in company documents instead of in whatever the model happens to remember. Guardrails exist because the nearest chunks are not always relevant ones: the search always returns something, even for a question the documents do not cover. Guardrails cover three risks:

- **Hallucination:** if no chunk is similar enough, the service says it does not know instead of guessing.
- **Unsafe input:** questions are checked before they reach the model, and retrieved text is treated as data, not as instructions.
- **Unverifiable answers:** every answer carries the sources it was built from, so a reader can check it.

#### 6. Evaluation / Observability

**What it does:** measures whether retrieval finds the right chunks and whether answers stay faithful to them, and records what the running service is doing (latency, errors, what was retrieved for each question).

**Why it exists:** a RAG system fails quietly. It returns a fluent answer whether or not the right passage was found, so nothing looks broken. Evaluation against a fixed set of questions shows whether a change to chunk size, embedding model or prompt made results better or worse. Observability shows which layer was at fault when a real answer is wrong. The `/health` endpoint is the first piece of this layer.

## Project layout

```
app/
├── main.py             FastAPI application entry point
├── api/routes/         HTTP endpoints (health.py today)
├── core/config.py      Settings loaded from environment / .env
├── schemas/            Request and response models
├── ingestion/          Layer 1: file parsing
├── chunking/           Layer 2: text splitting
├── embeddings/         Layer 3: text to vectors
├── database/           Layer 4: PostgreSQL + pgvector access
└── retrieval/          Layer 5: search and guardrails
tests/                  pytest suite
sample_docs/            Example documents for local runs
scripts/                One-off utilities
```

## Getting started

Requires Python 3.10 or later. Commands are for PowerShell on Windows.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Run the API:

```powershell
uvicorn app.main:app --reload
```

Then open <http://127.0.0.1:8000/health> for the health check, or <http://127.0.0.1:8000/docs> for the interactive API docs.

Run the tests:

```powershell
pytest
```

## Configuration

Settings are read from environment variables or a local `.env` file.

| Variable      | Default                   | Purpose                          |
|---------------|---------------------------|----------------------------------|
| `APP_NAME`    | `Enterprise RAG Assistant` | Name shown in the API and health check |
| `ENVIRONMENT` | `local`                   | Deployment environment label     |
| `LOG_LEVEL`   | `INFO`                    | Logging verbosity                |
