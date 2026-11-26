# IT Support RAG API (Version 2)

[GitHub repository](https://github.com/sainiswayam-9/IT-Support-RAG)

## Problem statement

When a VPN connection drops or a login fails, a help-desk agent needs a troubleshooting step they can try and a ticket they can refer to. Past resolutions may already contain the fix, but a keyword search can miss tickets that describe the same symptom differently. Even when it finds the right ticket, the agent still has to sift through the full thread to see what worked.

IT Support RAG indexes solved tickets by meaning and retrieves the most relevant excerpts for a new question. A local language model uses those excerpts to draft numbered troubleshooting steps. The API and browser UI include ticket IDs and snippets so agents can review the original evidence before applying the suggested fix.

## Tech stack

| Layer | Technology | How it is used |
| --- | --- | --- |
| API | ![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-00796B?style=flat-square&logo=fastapi&logoColor=white) | FastAPI runs on Uvicorn and exposes the query, streaming, reindex, and diagnostics endpoints. |
| Ingestion and retrieval | ![pandas](https://img.shields.io/badge/pandas-150458?style=flat-square&logo=pandas&logoColor=white) ![Qdrant](https://img.shields.io/badge/Qdrant-A81848?style=flat-square&logo=qdrant&logoColor=white) | pandas reads the ticket CSV. LlamaIndex chunks the records, builds the retrieval pipeline, and searches Qdrant by cosine similarity. |
| Embeddings | ![Hugging Face](https://img.shields.io/badge/Hugging%20Face-FFD54A?style=flat-square&logo=huggingface&logoColor=black) | `BAAI/bge-small-en-v1.5` embeds ticket chunks and incoming questions by default. |
| Answer generation | ![Ollama](https://img.shields.io/badge/Ollama-30363D?style=flat-square&logo=ollama&logoColor=white) ![Qwen](https://img.shields.io/badge/Qwen-5140A8?style=flat-square&logo=qwen&logoColor=white) | Ollama runs `qwen2.5:1.5b` by default and generates answers from the question and retrieved ticket context. |
| Browser UI | ![HTML5](https://img.shields.io/badge/HTML5-AD341B?style=flat-square&logo=html5&logoColor=white) ![CSS](https://img.shields.io/badge/CSS-6234A0?style=flat-square&logo=css&logoColor=white) ![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=flat-square&logo=javascript&logoColor=black) | A static web page calls the query API and displays the answer, response time, and ticket sources. |

See the [Python dependency manifest](requirements.txt), [bundled ticket CSV](data/solutions.csv), and [sample questions](que.txt).

## Features

- **CSV knowledge base.** pandas loads one LlamaIndex document per ticket. LlamaIndex splits the documents into chunks and indexes their embeddings in Qdrant. Startup reuses an existing collection, and `POST /reindex` rebuilds it from the CSV.
- **Local retrieval and generation.** Qdrant retrieves relevant chunks by cosine similarity. Ollama runs a local generation model to answer from the retrieved context.
- **API and browser UI.** FastAPI and Uvicorn expose JSON answers, a plain-text stream, health and stats endpoints, and Swagger UI. The tracked frontend shows the answer, timing, and source cards.
- **Logging.** The service writes INFO logs to the console and `rag.log` in the current directory.

## Architecture

```mermaid
flowchart LR
    Browser["Static browser UI"] -->|POST /query| API["FastAPI API"]
    Client["Swagger UI or HTTP client"] --> API
    API --> Engine["LlamaIndex RAG engine"]
    CSV["Solved tickets CSV"] -->|pandas reads on index build| Engine
    Engine -->|Split tickets into chunks| Split["SentenceSplitter"]
    Engine -->|Embed chunks and questions| Emb["Hugging Face embedding model"]
    Engine <-->|Store chunks and search vectors| DB[("Qdrant collection")]
    Engine <-->|Send question and context, receive answer| LLM["Ollama generation model"]
    API --> Logs["Console and rag.log"]
```

- The **browser UI** calls `POST /query` and renders the returned answer and source cards. Swagger UI and other HTTP clients can use all API routes.
- The **FastAPI API** validates requests, initializes the RAG engine at startup, and returns JSON or plain text.
- The **RAG engine** coordinates ingestion and retrieval through LlamaIndex. pandas reads CSV rows, and `SentenceSplitter` breaks the resulting documents into overlapping chunks.
- The **embedding model** converts both ticket chunks and questions into compatible vectors. **Qdrant** stores vectors and chunk payloads with ticket metadata, then ranks candidates by cosine similarity.
- **Ollama** generates text from the question and retrieved context. The **logger** records startup, errors, question text, and timing.

## Document ingestion and reindexing

```mermaid
flowchart TD
    Boot["API startup"] --> Init["Load model settings and connect to Qdrant"]
    Reindex["POST /reindex"] --> Delete["Delete the configured collection if present"]
    Delete -->|Success or collection absent| Init
    Delete -->|Deletion fails| Fail["Startup fails or /reindex returns HTTP 500"]
    Init --> Exists{"Configured collection found?"}
    Exists -->|Yes| Reuse["Load index from existing Qdrant collection"]
    Exists -->|No| Create["Create a 384-dimensional cosine collection"]
    Create --> Read["Read DATA_PATH with pandas"]
    Read --> Docs["Build one LlamaIndex document per row with ticket metadata"]
    Docs --> Split["Split by sentence with configured size and overlap"]
    Split --> Embed["Embed each chunk using EMBEDDING_MODEL"]
    Embed --> Upsert["Index vectors, chunk text, and metadata in Qdrant"]
    Reuse --> Ready["Create query engine with TOP_K and the QA prompt"]
    Upsert --> Ready
    Init -->|Initialization error| Fail
    Create -->|Qdrant cannot create collection| Fail
    Read -->|Unreadable CSV| Fail
    Docs -->|Required column missing| Fail
    Split -->|Chunking fails| Fail
    Embed -->|Embedding fails| Fail
    Upsert -->|Index write fails| Fail
    Reuse -->|Existing index cannot load| Fail
```

The CSV must include `ticket_id`, `subject`, `description`, `resolution`, `solution`, `category`, `priority`, `status`, and `tags`. Each row becomes a document containing its ID, subject, description, resolution, and solution. The document carries `ticket_id`, `subject`, `category`, `priority`, `status`, and `tags` as metadata. Chunks inherit the ticket metadata, so one ticket can appear more than once in query sources.

Startup checks whether a collection by that name exists before deciding to ingest. A failed collection listing is logged and treated as a miss. The service creates the collection before reading the CSV, so an indexing failure can leave an empty or incomplete collection that startup will subsequently reuse. After fixing the cause, initialize a fresh `COLLECTION_NAME` or reindex a disposable development collection. `POST /reindex` deletes the old collection before rebuilding, so a failed rebuild can leave the previous index unavailable.

## Query answering

```mermaid
flowchart TD
    Request["Send question to /query or /stream"] --> Validate{"Valid JSON body with a string question?"}
    Validate -->|No| BadInput["HTTP 422 validation error"]
    Validate -->|Yes| Query["Embed question with EMBEDDING_MODEL"]
    Query --> Retrieve["Search Qdrant by cosine similarity for TOP_K chunks"]
    Retrieve --> Results{"Any chunks returned?"}
    Results -->|Yes| Prompt["Pass context and question through QA_PROMPT"]
    Prompt --> Generate["Ollama generates answer or follows the insufficient-context instruction"]
    Results -->|No| Empty["LlamaIndex supplies its empty response and an empty source list"]
    Generate --> Format{"Requested route"}
    Empty --> Format
    Format -->|POST /query| JSON["Return answer, elapsed seconds, source count, and ticket snippets"]
    Format -->|POST /stream| Stream["Split complete answer on whitespace and yield text words"]
    Query -->|Embedding failure| Error["Query returns HTTP 500 or stream can terminate early"]
    Retrieve -->|Qdrant failure| Error
    Generate -->|Ollama failure| Error
```

The prompt asks for numbered troubleshooting steps grounded in the retrieved context. It asks the model to reply `I couldn't find relevant information in the knowledge base.` when the context does not answer the question. LlamaIndex handles an empty retrieval separately. Its empty-answer text depends on the installed version, while the API returns `total_sources: 0` with an empty `sources` array. The frontend displays **No sources returned** for that case.

`POST /query` returns source entries alongside the answer. Each entry has `ticket_id`, `subject`, `category`, `priority`, `status`, `tags`, and a `snippet` truncated to 250 characters plus an ellipsis when needed. The list is per chunk and gives ticket provenance. The answer text has no inline citation markers. Retrieval uses dense similarity without a reranker or minimum relevance threshold, so an unrelated question can still have returned sources. `POST /stream` sends only the already-generated answer in word-sized pieces.

## Local setup

Use Python 3.10 with `pip`, a running local Ollama service, and a Qdrant server. The Qdrant example uses Docker with its engine running. Allow network access on first setup to install dependencies, download the Hugging Face embedding weights, and pull the Ollama model.

From the repository root, create a virtual environment and install dependencies. In Windows PowerShell run the following.

```powershell
py -3.10 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On macOS or Linux with Python 3.10 available, use `python3.10 -m venv venv`, then `source venv/bin/activate` and the same install command. The manifest lists unpinned dependencies.

If you already have a local Qdrant container named `qdrant`, start it with `docker start qdrant`. For a fresh local instance, use the following command. It binds the HTTP port to loopback and keeps collection data in a named volume. [Qdrant installation guide](https://qdrant.tech/documentation/operations/installation/)

```sh
docker run -d --name qdrant -p 127.0.0.1:6333:6333 -v it-support-rag-qdrant:/qdrant/storage qdrant/qdrant
```

Start Ollama with `ollama serve` in a separate terminal if the service is not already running. In the project terminal, pull the configured generation model. [Ollama CLI reference](https://docs.ollama.com/cli)

```sh
ollama pull qwen2.5:1.5b
```

Create `.env` in the repository root with these local example values. `QDRANT_URL`, `COLLECTION_NAME`, and `DATA_PATH` have no defaults in the project. Use a dedicated collection for this checkout. Run from the repository root so the relative CSV path resolves correctly.

```dotenv
QDRANT_URL=http://127.0.0.1:6333
COLLECTION_NAME=it_knowledge_base
DATA_PATH=data/solutions.csv
EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
LLM_MODEL=qwen2.5:1.5b
CHUNK_SIZE=512
CHUNK_OVERLAP=50
TOP_K=5
LOG_LEVEL=INFO
```

| Variable | Meaning |
| --- | --- |
| `QDRANT_URL` | Qdrant HTTP endpoint. The application supplies only the URL to `QdrantClient`. |
| `COLLECTION_NAME` | Qdrant collection used for startup, retrieval, and reindexing. |
| `DATA_PATH` | CSV path read when a new index is built. |
| `EMBEDDING_MODEL` | Defaults to `BAAI/bge-small-en-v1.5`. The code creates collections with a fixed vector size of 384. Any replacement must produce 384-dimensional vectors and requires a fresh index with that model. |
| `LLM_MODEL` | Defaults to `qwen2.5:1.5b`. Pull the selected model into Ollama before querying. The integration uses Ollama's default local endpoint and a 120-second request timeout. |
| `CHUNK_SIZE`, `CHUNK_OVERLAP` | Default to 512 and 50 tokens, respectively. Rebuild after changing chunk parameters to apply them to stored chunks. |
| `TOP_K` | Defaults to five retrieved chunks. |
| `LOG_LEVEL` | Parsed with a default of `INFO`. The logger currently sets `INFO` directly. |

Start the API from the project root and wait for `Application Ready.` in the log. Open [Swagger UI](http://127.0.0.1:8000/docs) to make requests interactively.

```sh
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Local verification used an existing Python 3.10 environment, a native Qdrant process, and the cached default embedding model. A clean dependency install, the Docker command, and the default Ollama model download still need a local run.

## API quickstart and smoke test

| Method and path | Behavior |
| --- | --- |
| `GET /` | API name, version, and running status. |
| `GET /health` | Liveness response. It does not probe Qdrant or Ollama. |
| `GET /stats` | Configured collection, models, chunk settings, `top_k`, and number of CSV documents loaded into this process. |
| `POST /query` | JSON answer, elapsed seconds, source count, and source entries. |
| `POST /stream` | Plain-text word stream from the completed answer. |
| `POST /reindex` | Deletes the configured collection if present and builds it again. |

There is no automated test suite in the repository. With the API running, run the following checks in PowerShell. The health response should report `healthy`. The query response should contain `question`, `answer`, `response_time`, `total_sources`, and `sources`. The stream shows the answer as plain text. The same requests can be sent through Swagger UI.

```powershell
$api = 'http://127.0.0.1:8000'
$body = @{ question = 'How do I fix a VPN connection issue?' } | ConvertTo-Json -Compress
Invoke-RestMethod "$api/health"
Invoke-RestMethod "$api/stats"
Invoke-RestMethod "$api/query" -Method Post -ContentType 'application/json' -Body $body | ConvertTo-Json -Depth 6
Invoke-RestMethod "$api/stream" -Method Post -ContentType 'application/json' -Body $body
```

To check reindexing, use a disposable collection. Run `Invoke-RestMethod "$api/reindex" -Method Post`, confirm the success message, then repeat the stats and query requests. After an API restart using the same collection, retrieval should still work. `total_documents` can be zero on that restart because the process reused the index without rereading CSV rows.

## Browser quickstart

With the API running, serve the [tracked frontend](frontend/index.html) from another terminal in the repository root. No frontend build step is required.

```sh
python -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

Open the [browser UI](http://127.0.0.1:5500), enter the VPN question above, and choose **Ask**. The page displays the answer, response time, source count, and ticket cards. The API URL is set to `http://127.0.0.1:8000/query` in [frontend/script.js](frontend/script.js). To use a different backend address, update that constant.

<p align="center">
  <img src="pics/Screenshot%202026-07-04%20011604.png" alt="IT Support RAG browser preview 1" width="31%" />
  <img src="pics/Screenshot%202026-07-04%20011614.png" alt="IT Support RAG browser preview 2" width="31%" />
  <img src="pics/Screenshot%202026-07-04%20011625.png" alt="IT Support RAG browser preview 3" width="31%" />
</p>

## Troubleshooting and limits

- **API fails at startup.** Check `QDRANT_URL`, the collection name, and the CSV path and headers. A failed embedding download also stops startup. If Qdrant already has a collection created by a failed import, use a new name or rebuild the disposable collection after correcting the error.
- **Health passes but queries fail.** Check `ollama list` for the exact `LLM_MODEL` tag and confirm Ollama is running locally. Check `rag.log` for generation or Qdrant errors.
- **Ollama reports an out-of-memory error.** The project exposes `LLM_MODEL` but has no setting for the model's context window. Use a model that fits your available memory. In the installed LlamaIndex Ollama integration, the model's reported context length controls the requested context size.
- **Queries return stale tickets or vector errors after a config change.** Startup reuses an existing collection. Use a new collection or reindex after changing the dataset, model, or chunk settings. Changing the embedding size away from 384 also requires a code change.
- **The browser reports an error.** Verify the API responds at `127.0.0.1:8000`, and inspect `/query` in Swagger UI or check the server logs.
- **Local development access.** The API has no authentication and uses wildcard CORS. It logs question text, and source entries can expose ticket contents. Keep it on loopback and use sanitized CSV data for local testing.

The API routes are in [main.py](main.py), ingestion and retrieval are in [rag_engine.py](rag_engine.py), and model and storage settings are in [config.py](config.py). See [prompts.py](prompts.py) for the answer template and [logger.py](logger.py) for logging behavior.

## Author

Swayam Saini
