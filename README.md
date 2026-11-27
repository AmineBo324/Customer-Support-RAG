# AI Customer Support RAG

An AI-assisted customer support backend for answering questions about ShopAI policies and helping customers with orders, shipments, returns, refunds, and support tickets.

The backend combines a FastAPI API with a retrieval-augmented generation (RAG) pipeline. Policy documents are chunked and indexed for semantic and keyword retrieval; generated answers include source references. An agent endpoint can also use registered support tools to access customer and order data.

## What’s in this repository

- `backend/` — FastAPI application, support services, scripts, and tests.
- `data/policies/` — PDF policy documents used by the knowledge base.
- `data/index/` — generated BM25 document index, created during ingestion.

## Requirements

- Python 3.10 or later
- PostgreSQL
- Qdrant, available at `http://localhost:6333`
- Ollama with the `qwen2.5:3b` model for generated answers and agent conversations

The embedding model (`sentence-transformers/all-MiniLM-L6-v2`) is downloaded by Sentence Transformers when first used.

## Local setup

### 1. Install Python dependencies

From the repository root, run:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 2. Start the supporting services

Create a PostgreSQL database named `shopai`. The current database connection is defined in `backend/app/db/database.py`; update it there if your local PostgreSQL username, password, host, or database differs.

Start Qdrant on port `6333`. For example, with Docker:

```powershell
docker run --name shopai-qdrant -p 6333:6333 -p 6334:6334 -d qdrant/qdrant
```

Install and start [Ollama](https://ollama.com/), then download the configured model:

```powershell
ollama pull qwen2.5:3b
```

### 3. Create database tables and optional sample records

Run these commands from `backend/` with the virtual environment active:

```powershell
python -m scripts.init_db
python -m scripts.seed_db
```

The seed command adds sample customers and orders; it is optional.

### 4. Ingest the policy documents

From `backend/`, run:

```powershell
python -m scripts.ingest
```

This reads supported `.pdf` and `.txt` files under `data/`, creates embeddings, stores vectors in Qdrant, and writes the BM25 corpus to `data/index/bm25_documents.json`. Run ingestion again whenever the source documents change.

### 5. Run the API

Start the server from `backend/`:

```powershell
uvicorn app.main:app --reload
```

The API is available at `http://localhost:8000`. Interactive API documentation is at `http://localhost:8000/docs`; OpenAPI JSON is at `http://localhost:8000/openapi.json`.

## API overview

| Method | Path | Purpose | Authentication |
| --- | --- | --- | --- |
| `GET` | `/` | API status and version | No |
| `GET` | `/health` | Health check | No |
| `POST` | `/search` | Semantic search against Qdrant | No |
| `POST` | `/retrieve` | Search the initialized knowledge base | No |
| `POST` | `/ask` | Generate an answer grounded in retrieved policy content | No |
| `POST` | `/auth/register` | Register a customer | No |
| `POST` | `/auth/login` | Log in and receive a bearer token | No |
| `POST` | `/agent` | Run an agent conversation with customer-support tools | Bearer token |

Example policy question:

```powershell
curl.exe -X POST http://localhost:8000/ask `
  -H "Content-Type: application/json" `
  -d '{"query":"How long do I have to return a product?","top_k":5}'
```

Example login:

```powershell
curl.exe -X POST http://localhost:8000/auth/login `
  -H "Content-Type: application/json" `
  -d '{"email":"customer@example.com","password":"your-password"}'
```

Pass the returned `access_token` to `/agent` as `Authorization: Bearer <access_token>`. The agent request body contains a `conversation_id` and a `message`.

## Project layout

```text
backend/
  app/
    api/        FastAPI routes and authentication dependencies
    db/         SQLAlchemy database setup and models
    services/   Ingestion, retrieval, RAG, auth, and conversation services
    tools/      Order, return, shipment, and ticket tools for the agent
  scripts/      Database setup, sample data, and document ingestion
  test_*.py     Backend service and retrieval test scripts
data/
  policies/     Source PDF policy documents
  index/        Generated BM25 corpus
```

## Development and security notes

- Start the API from `backend/`; the ingestion and BM25 index paths are relative to that working directory.
- API startup loads the BM25 index, so ingest the documents before starting the server.
- Local service addresses, the PostgreSQL connection, and the JWT signing key are currently configured in source code rather than environment variables. Replace development settings before deployment; in particular, set a private JWT key and secure database credentials.
- This project currently contains the backend and data files; no frontend setup is included.
