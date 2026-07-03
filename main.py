"""
=========================================================
FastAPI Application
=========================================================
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from rag_engine import RAGEngine
from logger import logger

from fastapi.middleware.cors import CORSMiddleware


# ==========================================================
# Create RAG Engine
# ==========================================================

rag_engine = RAGEngine()


# ==========================================================
# Application Lifespan
# ==========================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Starting Application...")

    await rag_engine.initialize()

    logger.info("Application Ready.")

    yield

    logger.info("Application Shutdown.")


# ==========================================================
# FastAPI
# ==========================================================

app = FastAPI(

    title="IT Support RAG API",

    version="2.0.0",

    description="Production Ready RAG API",

    lifespan=lifespan

)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # For development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================================
# Request Models
# ==========================================================

class QueryRequest(BaseModel):

    question: str



# ==========================================================
# Home Endpoint
# ==========================================================

@app.get("/")
async def home():

    return {

        "message": "IT Support RAG API",

        "version": "2.0.0",

        "status": "Running"

    }


# ==========================================================
# Health Endpoint
# ==========================================================

@app.get("/health")
async def health():

    return {

        "status": "healthy",

        "message": "RAG Engine is Running"

    }


# ==========================================================
# Statistics Endpoint
# ==========================================================

@app.get("/stats")
async def stats():

    return await rag_engine.get_stats()


# ==========================================================
# Query Endpoint
# ==========================================================

@app.post("/query")
async def query(request: QueryRequest):

    try:

        result = await rag_engine.query(
            request.question
        )

        return result

    except Exception as e:

        logger.error(f"Query Error : {e}")

        raise HTTPException(

            status_code=500,

            detail=str(e)

        )
    

# ==========================================================
# Stream Response
# ==========================================================

@app.post("/stream")
async def stream(request: QueryRequest):

    try:

        return StreamingResponse(

            rag_engine.stream_query(request.question),

            media_type="text/plain"

        )

    except Exception as e:

        logger.error(f"Streaming Error : {e}")

        raise HTTPException(

            status_code=500,

            detail=str(e)

        )
    

# ==========================================================
# Reindex Knowledge Base
# ==========================================================

@app.post("/reindex")
async def reindex():

    try:

        logger.info("Reindexing Knowledge Base...")

        # Remove Existing Collection
        rag_engine.delete_collection()

        # Rebuild Everything
        await rag_engine.initialize()

        logger.info("Knowledge Base Reindexed Successfully.")

        return {

            "message": "Knowledge Base Reindexed Successfully."

        }

    except Exception as e:

        logger.error(f"Reindex Error : {e}")

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )