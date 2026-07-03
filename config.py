"""
Application Configuration
"""

import os
from dotenv import load_dotenv

load_dotenv()

# -----------------------------
# Qdrant
# -----------------------------

QDRANT_URL = os.getenv("QDRANT_URL")

COLLECTION_NAME = os.getenv("COLLECTION_NAME")

# -----------------------------
# Dataset
# -----------------------------

DATA_PATH = os.getenv("DATA_PATH")

# -----------------------------
# Models
# -----------------------------

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "BAAI/bge-small-en-v1.5"
)

LLM_MODEL = os.getenv(
    "LLM_MODEL",
    "qwen2.5:1.5b"
)

# -----------------------------
# Chunking
# -----------------------------

CHUNK_SIZE = int(
    os.getenv("CHUNK_SIZE", 512)
)

CHUNK_OVERLAP = int(
    os.getenv("CHUNK_OVERLAP", 50)
)

# -----------------------------
# Retrieval
# -----------------------------

TOP_K = int(
    os.getenv("TOP_K", 5)
)

# -----------------------------
# Logging
# -----------------------------

LOG_LEVEL = os.getenv(
    "LOG_LEVEL",
    "INFO"
)