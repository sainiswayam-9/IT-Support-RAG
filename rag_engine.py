"""
=========================================================
RAG Engine
=========================================================
"""

import os
import time
from typing import List, Dict, Any

import pandas as pd

# =========================================================
# LlamaIndex
# =========================================================

from llama_index.core import (
    Document,
    Settings,
    StorageContext,
    VectorStoreIndex,
)

from llama_index.core.node_parser import SentenceSplitter
from llama_index.vector_stores.qdrant import QdrantVectorStore

# =========================================================
# Local Models
# =========================================================

from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.ollama import Ollama

# =========================================================
# Qdrant
# =========================================================

from qdrant_client import QdrantClient
from qdrant_client.models import (
    VectorParams,
    Distance
)

# =========================================================
# Local Files
# =========================================================

from config import *
from prompts import QA_PROMPT
from logger import logger


# =========================================================
# RAG Engine
# =========================================================

class RAGEngine:

    def __init__(self):

        # -----------------------------
        # Configuration
        # -----------------------------

        self.data_path = DATA_PATH

        self.qdrant_url = QDRANT_URL

        self.collection_name = COLLECTION_NAME

        self.chunk_size = CHUNK_SIZE

        self.chunk_overlap = CHUNK_OVERLAP

        self.top_k = TOP_K

        # -----------------------------
        # Runtime Objects
        # -----------------------------

        self.client = None

        self.vector_store = None

        self.storage_context = None

        self.index = None

        self.query_engine = None

        self.documents = []

        # -----------------------------
        # Configure Models
        # -----------------------------

        self.configure_models()


    # =========================================================
    # Configure Models
    # =========================================================

    def configure_models(self):
        """
        Configure the embedding model,
        LLM and chunking strategy.
        """

        logger.info("Loading Embedding Model...")

        Settings.embed_model = HuggingFaceEmbedding(
            model_name=EMBEDDING_MODEL
        )

        logger.info(f"Embedding Model Loaded : {EMBEDDING_MODEL}")

        logger.info("Loading LLM...")

        Settings.llm = Ollama(
            model=LLM_MODEL,
            request_timeout=120.0
        )

        logger.info(f"LLM Loaded : {LLM_MODEL}")

        logger.info("Configuring Sentence Splitter...")

        Settings.node_parser = SentenceSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap
        )

        logger.info("Sentence Splitter Ready.")

        self.qa_prompt = QA_PROMPT

        logger.info("Prompt Template Loaded.")


    # =========================================================
    # Initialize RAG Engine
    # =========================================================

    async def initialize(self):
        """
        Initialize the complete RAG pipeline.
        """

        logger.info("Initializing RAG Engine...")

        # Configure Models
        self.configure_models()

        # Connect to Qdrant
        self.connect_qdrant()

        # Collection Check
        if self.collection_exists():

            logger.info("Existing Collection Found.")

            self.load_existing_index()

        else:

            logger.info("Creating New Knowledge Base...")

            self.create_collection()

            await self.load_documents()

            await self.build_index()

        # Create Query Engine
        self.query_engine = self.index.as_query_engine(

            similarity_top_k=self.top_k,

            text_qa_template=self.qa_prompt

        )

        logger.info("RAG Engine Ready.")


    # =========================================================
    # Connect to Qdrant
    # =========================================================

    def connect_qdrant(self):
        """
        Connect to the Qdrant Vector Database.
        """

        logger.info("Connecting to Qdrant...")

        self.client = QdrantClient(
            url=self.qdrant_url
        )

        self.vector_store = QdrantVectorStore(
            client=self.client,
            collection_name=self.collection_name
        )

        self.storage_context = StorageContext.from_defaults(
            vector_store=self.vector_store
        )

        logger.info("Connected to Qdrant Successfully.")


    # =========================================================
    # Check Collection
    # =========================================================

    def collection_exists(self) -> bool:
        """
        Check whether the Qdrant collection already exists.
        """

        logger.info("Checking Collection...")

        try:

            collections = self.client.get_collections()

            existing_collections = [
                collection.name
                for collection in collections.collections
            ]

            if self.collection_name in existing_collections:

                logger.info("Collection Found.")

                return True

            logger.info("Collection Not Found.")

            return False

        except Exception as e:

            logger.error(f"Error : {e}")

            return False
        

    # =========================================================
    # Load Documents
    # =========================================================

    async def load_documents(self):
        """
        Load the CSV knowledge base and convert each row
        into a LlamaIndex Document.
        """

        logger.info("Loading Knowledge Base...")

        df = pd.read_csv(self.data_path)

        self.documents = []

        for _, row in df.iterrows():

            text = f"""
Ticket ID: {row['ticket_id']}

Subject: {row['subject']}

Description:
{row['description']}

Resolution:
{row['resolution']}

Solution:
{row['solution']}
"""

            metadata = {

                "ticket_id": row["ticket_id"],

                "subject": row["subject"],

                "category": row["category"],

                "priority": row["priority"],

                "status": row["status"],

                "tags": row["tags"]

            }

            self.documents.append(

                Document(

                    text=text,

                    metadata=metadata

                )

            )

        logger.info(f"{len(self.documents)} Documents Loaded Successfully.")


    # =========================================================
    # Build Vector Index
    # =========================================================

    async def build_index(self):
        """
        Create the vector index from the loaded documents.
        """

        logger.info("Building Vector Index...")

        self.index = VectorStoreIndex.from_documents(

            documents=self.documents,

            storage_context=self.storage_context,

            show_progress=True

        )

        logger.info("Vector Index Created Successfully.")


    # =========================================================
    # Load Existing Index
    # =========================================================

    def load_existing_index(self):
        """
        Load an existing vector index from Qdrant.
        """

        logger.info("Loading Existing Vector Index...")

        self.index = VectorStoreIndex.from_vector_store(

            vector_store=self.vector_store

        )

        logger.info("Existing Vector Index Loaded Successfully.")


    # =========================================================
    # Create Collection
    # =========================================================

    def create_collection(self):
        """
        Create a new Qdrant collection.
        """

        logger.info("Creating Collection...")

        self.client.create_collection(

            collection_name=self.collection_name,

            vectors_config=VectorParams(

                size=384,

                distance=Distance.COSINE

            )

        )

        logger.info("Collection Created Successfully.")


    # =========================================================
    # Delete Collection
    # =========================================================

    def delete_collection(self):
        """
        Delete the existing Qdrant collection.
        """

        logger.info("Deleting Existing Collection...")

        if self.collection_exists():

            self.client.delete_collection(
                collection_name=self.collection_name
            )

            logger.info("Collection Deleted Successfully.")

        else:

            logger.info("Collection Does Not Exist.")


    # =========================================================
    # Query Knowledge Base
    # =========================================================

    async def query(self, question: str) -> Dict[str, Any]:
        """
        Query the Knowledge Base using RAG.
        """

        logger.info(f"Question Received: {question}")

        if self.query_engine is None:
            raise RuntimeError(
                "Query Engine is not initialized."
            )

        # -----------------------------
        # Start Timer
        # -----------------------------

        total_start = time.perf_counter()

        # -----------------------------
        # Query
        # -----------------------------

        response = self.query_engine.query(question)

        total_end = time.perf_counter()

        total_time = round(
            total_end - total_start,
            3
        )

        logger.info(f"Response Generated in {total_time} sec")

        answer = str(response)

        sources = []

        if hasattr(response, "source_nodes"):

            for node in response.source_nodes:

                metadata = node.node.metadata

                snippet = node.node.get_content()

                if len(snippet) > 250:
                    snippet = snippet[:250] + "..."

                sources.append({

                    "ticket_id": metadata.get(
                        "ticket_id",
                        "Unknown"
                    ),

                    "subject": metadata.get(
                        "subject",
                        "Unknown"
                    ),

                    "category": metadata.get(
                        "category",
                        "Unknown"
                    ),

                    "priority": metadata.get(
                        "priority",
                        "Unknown"
                    ),

                    "status": metadata.get(
                        "status",
                        "Unknown"
                    ),

                    "tags": metadata.get(
                        "tags",
                        "Unknown"
                    ),

                    "snippet": snippet

                })

        logger.info(f"Retrieved {len(sources)} Source Documents")

        return {

            "question": question,

            "answer": answer,

            "response_time": total_time,

            "total_sources": len(sources),

            "sources": sources

        }


    # =========================================================
    # Stream Query
    # =========================================================

    async def stream_query(self, question: str):
        """
        Stream the response from the LLM.
        """

        logger.info(f"Streaming Question : {question}")

        if self.query_engine is None:
            raise RuntimeError(
                "Query Engine is not initialized."
            )

        response = self.query_engine.query(question)

        answer = str(response)

        for word in answer.split():

            yield word + " "


    # =========================================================
    # Get Statistics
    # =========================================================

    async def get_stats(self) -> Dict[str, Any]:
        """
        Return information about the current
        RAG Knowledge Base.
        """

        logger.info("Fetching Knowledge Base Statistics...")

        return {

            "collection_name": self.collection_name,

            "total_documents": len(self.documents),

            "embedding_model": EMBEDDING_MODEL,

            "llm_model": LLM_MODEL,

            "chunk_size": self.chunk_size,

            "chunk_overlap": self.chunk_overlap,

            "top_k": self.top_k

        }
    
