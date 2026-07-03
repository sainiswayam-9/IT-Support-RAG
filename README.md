# IT Support RAG API (Version 2)

## Overview
IT Support RAG API is a production-style Retrieval-Augmented Generation (RAG) backend built using FastAPI, Qdrant, Hugging Face Embeddings, and Ollama. It retrieves relevant IT support tickets from a vector database and generates context-aware answers using a local LLM.

## Architecture
```text
User
  ↓
FastAPI
  ↓
Embedding Model (BAAI/bge-small-en-v1.5)
  ↓
Qdrant Vector Search
  ↓
Top-K Relevant Documents
  ↓
Custom Prompt
  ↓
Ollama (Qwen2.5:1.5B)
  ↓
Generated Answer
```

## Tech Stack
- FastAPI
- Ollama
- Qwen2.5:1.5B
- Hugging Face Embeddings (BAAI/bge-small-en-v1.5)
- Qdrant
- LlamaIndex
- Docker
- Pandas
- Python

## Features (Version 2)
- Local RAG Pipeline
- Qdrant Vector Database
- Hugging Face Embeddings
- Ollama Local LLM
- Collection Reuse
- Automatic CSV Indexing
- Reindex Endpoint
- Streaming Endpoint
- Custom Prompt
- Logging
- Health Endpoint
- Stats Endpoint
- Swagger UI

## Project Structure
```text
RAG_V2/
├── data/
│   └── solutions.csv
├── config.py
├── logger.py
├── prompts.py
├── rag_engine.py
├── main.py
├── requirements.txt
├── README.md
└── .env
```

## API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | / | Home |
| GET | /health | Health Check |
| GET | /stats | Statistics |
| POST | /query | Ask Questions |
| POST | /stream | Streaming Responses |
| POST | /reindex | Rebuild Knowledge Base |

## Environment Variables

```env
QDRANT_URL=http://localhost:6333
COLLECTION_NAME=it_knowledge_base
DATA_PATH=data/solutions.csv

EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
LLM_MODEL=qwen2.5:1.5b

CHUNK_SIZE=512
CHUNK_OVERLAP=50
TOP_K=5

LOG_LEVEL=INFO
```

## Run

```bash
py -3.10 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
docker start qdrant
ollama serve
uvicorn main:app --reload
```

Open:
http://127.0.0.1:8000/docs

## Workflow

1. User asks a question.
2. Embedding is generated.
3. Qdrant retrieves relevant tickets.
4. Context is inserted into a custom prompt.
5. Ollama generates the answer.
6. API returns the answer and supporting sources.

# Version 3 Roadmap

## Retrieval
- Hybrid Search
- Cross-Encoder Reranking
- Metadata Filters
- Confidence Scores

## LLM
- Conversation Memory
- Better Prompt Engineering
- Structured JSON Output
- Source Citations

## Performance
- Embedding Cache
- Response Cache
- Async Processing
- Batch Indexing

## Production
- Docker Compose
- JWT Authentication
- Monitoring & Metrics
- CI/CD
- Unit Tests

## User Experience
- Chat UI
- File Upload
- Conversation History
- Admin Dashboard

## Author

Swayam Saini

Built with FastAPI, Qdrant, Hugging Face Embeddings, and Ollama.

## Frontend

The simple HTML, CSS, and JavaScript frontend now lives in [frontend](frontend).

### Preview

<p align="center">
  <img src="pics/Screenshot%202026-07-04%20011604.png" alt="Web app preview 1" width="31%" />
  <img src="pics/Screenshot%202026-07-04%20011614.png" alt="Web app preview 2" width="31%" />
  <img src="pics/Screenshot%202026-07-04%20011625.png" alt="Web app preview 3" width="31%" />
</p>

### Start and Open in Browser

From the project root, run:

```bash
cd frontend
py -m http.server 5500
```

Then open this address in your browser:

```text
http://127.0.0.1:5500
```

If you want to open the page automatically on Windows, run this in a second terminal after starting the server:

```bash
start http://127.0.0.1:5500
```

The frontend connects to the FastAPI backend at:

```text
http://127.0.0.1:8000/query
```

