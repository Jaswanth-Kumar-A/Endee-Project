"""
Configuration Guide for RAG Agent System

This document explains how to configure each component of the system.
"""

# ============================================================================
# 1. DOCUMENT INGESTION CONFIGURATION
# ============================================================================

# File: ingestion/chunker.py
# Adjust chunking behavior:

"""
from ingestion.chunker import DocumentChunker

# Default configuration (per Tech Stack specification)
chunker = DocumentChunker(
    chunk_size=350,        # Target tokens per chunk (300-400 recommended)
    overlap_ratio=0.25,    # Overlap percentage (20-30% recommended)
    min_chunk_size=50      # Minimum chunk size in tokens
)

# For verbose documents (technical papers):
chunker = DocumentChunker(chunk_size=400, overlap_ratio=0.30)

# For short documents:
chunker = DocumentChunker(chunk_size=300, overlap_ratio=0.20)
"""


# ============================================================================
# 2. VECTOR STORAGE CONFIGURATION
# ============================================================================

# File: ingestion/embed_store.py
# Adjust embedding model and vector database:

"""
from ingestion.embed_store import EmbeddingPipeline

# Using CPU (default, good for most setups)
pipeline = EmbeddingPipeline(
    db_path='data/vector_store.json',
    device='cpu'
)

# Using GPU (if CUDA available)
pipeline = EmbeddingPipeline(
    db_path='data/vector_store.json',
    device='cuda'
)

# Note on Endee integration:
# When Endee Python library becomes available, replace VectorStore class with:
# from endee import EndeeClient
# and adjust db_path to point to Endee instance.
"""


# ============================================================================
# 3. RETRIEVAL CONFIGURATION
# ============================================================================

# File: retrieval/search.py
# Adjust retrieval behavior:

"""
from retrieval.search import SemanticRetriever, RetrieverConfig

# Default configuration
config = RetrieverConfig(
    top_k=5,                      # Number of results to retrieve
    similarity_threshold=0.3,      # Minimum similarity score (0-1)
    include_metadata=True          # Include chunk metadata
)

# For more selective retrieval (fewer, higher quality results):
config = RetrieverConfig(
    top_k=3,
    similarity_threshold=0.5
)

# For broader retrieval (more results, lower threshold):
config = RetrieverConfig(
    top_k=10,
    similarity_threshold=0.2
)

retriever = SemanticRetriever(
    embedding_pipeline=embedding_pipeline,
    config=config
)
"""


# ============================================================================
# 4. RAG AGENT CONFIGURATION
# ============================================================================

# File: agent/rag_agent.py
# Adjust agent decision logic:

"""
from agent.rag_agent import RAGAgent

# Default configuration (balanced between recall and precision)
agent = RAGAgent(
    retriever=retriever,
    min_similarity_score=0.3,      # Minimum score for context validity
    min_results_for_context=1,     # Minimum number of chunks needed
    use_context_always=False       # Whether to always attempt retrieval
)

# Stricter agent (fewer false positives):
agent = RAGAgent(
    retriever=retriever,
    min_similarity_score=0.5,
    min_results_for_context=2,
    use_context_always=False
)

# Lenient agent (more retrieval attempts):
agent = RAGAgent(
    retriever=retriever,
    min_similarity_score=0.2,
    min_results_for_context=1,
    use_context_always=True
)
"""


# ============================================================================
# 5. LLM CONFIGURATION
# ============================================================================

# File: generation/llm.py
# Adjust LLM settings:

"""
from generation.llm import LLMConfig, GenerationPipeline

# Using Ollama with LLaMA (default, recommended for local)
config = LLMConfig(
    provider="ollama",
    model="llama2",                # Options: llama2, mistral, etc.
    temperature=0.3,              # Lower = more deterministic (0-1)
    max_tokens=512,               # Maximum response length
    ollama_url="http://localhost:11434"
)

# Using Ollama with Mistral (faster)
config = LLMConfig(
    provider="ollama",
    model="mistral",
    temperature=0.2,
    max_tokens=512
)

# Using OpenAI API (requires OPENAI_API_KEY env var)
config = LLMConfig(
    provider="openai",
    model="gpt-3.5-turbo",
    temperature=0.3,
    max_tokens=512
)

# High creativity (for exploratory questions):
config = LLMConfig(
    provider="ollama",
    model="llama2",
    temperature=0.7,
    max_tokens=1024
)

# High precision (for factual questions):
config = LLMConfig(
    provider="ollama",
    model="llama2",
    temperature=0.1,
    max_tokens=256
)

pipeline = GenerationPipeline(config)
"""


# ============================================================================
# 6. API CONFIGURATION
# ============================================================================

# File: api/main.py
# Adjust API behavior:

"""
# In api/main.py, modify these parameters:

# FastAPI configuration
app = FastAPI(
    title="Custom Title",
    description="Custom description",
    version="1.0.0"
)

# Startup settings
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",           # Bind to all interfaces
        port=8000,                # Server port
        log_level="info",         # Logging level
        workers=1                 # Number of workers
    )

# For production with multiple workers:
# gunicorn -w 4 -b 0.0.0.0:8000 api.main:app
"""


# ============================================================================
# 7. ENVIRONMENT VARIABLES
# ============================================================================

"""
Create a .env file in the project root:

# LLM Configuration
LLM_PROVIDER=ollama              # or "openai"
LLM_MODEL=llama2                 # or "gpt-3.5-turbo"
OLLAMA_URL=http://localhost:11434

# OpenAI Configuration
OPENAI_API_KEY=your-api-key      # Required only if using OpenAI

# Vector Store Configuration
VECTOR_DB_PATH=data/vector_store.json

# Embedding Configuration
EMBEDDING_DEVICE=cpu             # or "cuda"

# System Configuration
LOG_LEVEL=INFO                   # DEBUG, INFO, WARNING, ERROR
DEBUG=false                      # Enable debug mode
"""


# ============================================================================
# 8. STREAMLIT UI CONFIGURATION
# ============================================================================

"""
Create a .streamlit/config.toml file:

[theme]
primaryColor = "#4caf50"
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f0f2f6"
textColor = "#262730"

[server]
port = 8501
headless = true
runOnSave = true

[client]
showErrorDetails = true
"""


# ============================================================================
# 9. LOGGING CONFIGURATION
# ============================================================================

"""
Create a logging_config.py file for advanced logging:

import logging
import logging.config

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        },
    },
    "handlers": {
        "default": {
            "level": "INFO",
            "class": "logging.StreamHandler",
            "formatter": "standard",
        },
        "file": {
            "level": "DEBUG",
            "class": "logging.FileHandler",
            "filename": "rag_agent.log",
            "formatter": "standard",
        },
    },
    "loggers": {
        "": {
            "handlers": ["default", "file"],
            "level": "INFO",
            "propagate": True
        }
    }
}

logging.config.dictConfig(LOGGING_CONFIG)
"""


# ============================================================================
# 10. PERFORMANCE TUNING
# ============================================================================

"""
RETRIEVAL SPEED:
- Increase top_k if getting slow retrievals
- Decrease chunk overlap if storage is issue
- Use GPU for embeddings if available

GENERATION SPEED:
- Use Mistral instead of LLaMA (faster)
- Reduce max_tokens
- Use OpenAI for faster responses

MEMORY USAGE:
- Reduce chunk_size if memory constrained
- Use lower-dimensional embeddings
- Implement batch processing for ingestion

ACCURACY:
- Increase chunk_size for better context
- Lower similarity_threshold for recall
- Increase min_results_for_context for precision
"""


# ============================================================================
# 11. EXAMPLE: PRODUCTION CONFIGURATION
# ============================================================================

"""
# For a production deployment:

# Chunking (balanced)
chunker = DocumentChunker(chunk_size=350, overlap_ratio=0.25)

# Retrieval (precise)
config = RetrieverConfig(top_k=5, similarity_threshold=0.4)

# Agent (strict)
agent = RAGAgent(
    retriever=retriever,
    min_similarity_score=0.4,
    min_results_for_context=1
)

# LLM (reliable)
llm_config = LLMConfig(
    provider="openai",
    model="gpt-3.5-turbo",
    temperature=0.2,
    max_tokens=512
)

# API (scalable)
# Use gunicorn with 4 workers
# Enable request logging
# Use database for vector store
"""


print(__doc__)
