"""
FastAPI Backend for RAG Agent System

Exposes REST API endpoints for:
    - Document ingestion
    - Query processing
    - Agent decision visibility
    - System health

Endpoints:
    POST /ingest - Upload and process documents
    POST /query - Submit user query and get answer
    GET /health - System status
    GET /stats - System statistics
    GET /trace - Get last agent decision trace

Author: Jaswanth
"""

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import os
from pathlib import Path
import uuid

# Import RAG system modules
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from ingestion.loader import DocumentLoader
from ingestion.chunker import DocumentChunker
from ingestion.embed_store import EmbeddingPipeline
from retrieval.search import SemanticRetriever, RetrieverConfig
from agent.rag_agent import RAGAgent
from generation.llm import LLMConfig, GenerationPipeline


# Pydantic models for request/response
class QueryRequest(BaseModel):
    """User query request model."""
    query: str
    top_k: int = 5


class QueryResponse(BaseModel):
    """Query response model."""
    query: str
    answer: str
    sources: List[Dict[str, Any]]
    agent_decision: str
    reasoning: str


class IngestResponse(BaseModel):
    """Document ingestion response model."""
    status: str
    documents_ingested: int
    total_chunks: int
    message: str


# Initialize FastAPI app
app = FastAPI(
    title="RAG Agent–Based Smart Document Assistant",
    description="Production-ready RAG system with agent decision logic",
    version="1.0.0"
)

# Global state (in production, use database)
_system_state = {
    'embeddings_pipeline': None,
    'retriever': None,
    'rag_agent': None,
    'generation_pipeline': None,
    'loaded_documents': [],
    'last_query_trace': {}
}


def _initialize_system() -> None:
    """Initialize RAG system components on startup."""
    print("Initializing RAG Agent System...")
    
    try:
        # Initialize embedding pipeline
        _system_state['embeddings_pipeline'] = EmbeddingPipeline(
            db_path='data/vector_store.json',
            device='cpu'
        )
        
        # Initialize retriever
        config = RetrieverConfig(top_k=5, similarity_threshold=0.3)
        _system_state['retriever'] = SemanticRetriever(
            embedding_pipeline=_system_state['embeddings_pipeline'],
            config=config
        )
        
        # Initialize RAG agent
        _system_state['rag_agent'] = RAGAgent(
            retriever=_system_state['retriever'],
            min_similarity_score=0.3
        )
        
        # Initialize LLM
        llm_config = LLMConfig(
            provider="ollama",
            model="llama2",
            temperature=0.3,
            max_tokens=512
        )
        _system_state['generation_pipeline'] = GenerationPipeline(llm_config)
        
        print("✓ RAG system initialized successfully")
        
    except Exception as e:
        print(f"✗ System initialization failed: {e}")
        raise


# Note: Startup event removed - initialization happens in run_server.py


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    Check system health and component status.
    
    Returns:
        Health status of all components
    """
    return {
        'status': 'healthy',
        'embedding_pipeline': _system_state['embeddings_pipeline'] is not None,
        'retriever': _system_state['retriever'] is not None,
        'rag_agent': _system_state['rag_agent'] is not None,
        'generation_pipeline': _system_state['generation_pipeline'] is not None
    }


@app.get("/stats")
async def system_stats() -> Dict[str, Any]:
    """
    Get system statistics.
    
    Returns:
        Statistics about documents, chunks, and vector store
    """
    pipeline = _system_state['embeddings_pipeline']
    
    if not pipeline:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    return {
        'documents_loaded': len(_system_state['loaded_documents']),
        'vector_store_stats': pipeline.store.get_stats(),
        'embedding_model': 'all-MiniLM-L6-v2',
        'embedding_dimension': 384
    }


@app.post("/ingest", response_model=IngestResponse)
async def ingest_documents(
    files: List[UploadFile] = File(...),
    background_tasks: BackgroundTasks = None
) -> IngestResponse:
    """
    Ingest documents into the system.
    
    Process:
        1. Save uploaded files temporarily
        2. Load documents using DocumentLoader
        3. Chunk documents using DocumentChunker
        4. Generate embeddings using EmbeddingPipeline
        5. Store vectors in VectorStore
        
    Args:
        files: List of uploaded files (PDF or TXT)
        
    Returns:
        IngestResponse with status and statistics
        
    Error Handling:
        Returns 400 for unsupported formats
        Returns 500 for processing errors
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    try:
        # Create temporary directory
        temp_dir = Path('data/temp_uploads')
        temp_dir.mkdir(parents=True, exist_ok=True)
        
        # Save uploaded files
        saved_paths = []
        for file in files:
            if file.filename.endswith(('.pdf', '.txt')):
                file_path = temp_dir / file.filename
                content = await file.read()
                with open(file_path, 'wb') as f:
                    f.write(content)
                saved_paths.append(str(file_path))
            else:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unsupported format: {file.filename}. Use PDF or TXT"
                )
        
        # Load documents
        loader = DocumentLoader()
        documents = []
        for path in saved_paths:
            try:
                doc = loader.load_document(path)
                documents.append(doc)
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Failed to load {path}: {e}")
        
        # Chunk documents
        chunker = DocumentChunker(chunk_size=350, overlap_ratio=0.25)
        chunks = chunker.chunk_multiple_documents(documents)
        
        # Process embeddings and store
        pipeline = _system_state['embeddings_pipeline']
        pipeline.process_chunks(chunks)
        
        # Update state
        _system_state['loaded_documents'].extend(documents)
        
        # Cleanup temp files in background
        for path in saved_paths:
            os.remove(path)
        
        return IngestResponse(
            status='success',
            documents_ingested=len(documents),
            total_chunks=len(chunks),
            message=f"Successfully ingested {len(documents)} documents with {len(chunks)} chunks"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")


@app.post("/query", response_model=QueryResponse)
async def process_query(request: QueryRequest) -> QueryResponse:
    """
    Process user query through RAG pipeline.
    
    Pipeline:
        1. RAG Agent classifies query
        2. Agent retrieves relevant context if needed
        3. Agent validates context quality
        4. If context sufficient: LLM generates answer
        5. If context insufficient: Return "not found" message
        
    Args:
        request: QueryRequest with 'query' and optional 'top_k'
        
    Returns:
        QueryResponse with answer, sources, and decision reasoning
        
    Demonstrates:
        - Explicit agent decision logic
        - Context-grounded generation
        - Source attribution
    """
    if not request.query or not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    try:
        # Get system components
        agent = _system_state['rag_agent']
        generation = _system_state['generation_pipeline']
        retriever = _system_state['retriever']
        
        if not all([agent, generation, retriever]):
            raise HTTPException(status_code=503, detail="System not fully initialized")
        
        # Update retriever top_k if specified
        if request.top_k:
            retriever.update_config(top_k=request.top_k)
        
        # Step 1: RAG Agent processes query
        agent_response = agent.process_query(request.query)
        _system_state['last_query_trace'] = agent_response['trace']
        
        # Step 2: Check agent decision
        if not agent_response['should_generate']:
            # Block generation - return agent's reasoning
            return QueryResponse(
                query=request.query,
                answer=agent_response['reasoning'],
                sources=[],
                agent_decision=agent_response['decision'],
                reasoning=agent_response['reasoning']
            )
        
        # Step 3: Generate answer with context
        context_chunks = agent_response['retrieved_context'].get('chunks', [])
        
        if agent_response['use_context'] and context_chunks:
            generation_response = generation.generate(request.query, context_chunks)
        else:
            # Generate without context (conversational queries)
            generation_response = generation.generate(request.query, [])
        
        # Extract answer
        if generation_response.get('success'):
            answer = generation_response['answer']
        else:
            answer = generation_response.get('answer', 'Error generating answer')
        
        # Format sources from context
        sources = [
            {
                'document': chunk['document_name'],
                'chunk_id': chunk['chunk_id'],
                'similarity': chunk.get('similarity', 0)
            }
            for chunk in context_chunks
        ]
        
        return QueryResponse(
            query=request.query,
            answer=answer,
            sources=sources,
            agent_decision=agent_response['decision'],
            reasoning=agent_response['reasoning']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query processing failed: {str(e)}")


@app.get("/trace")
async def get_last_trace() -> Dict[str, Any]:
    """
    Get trace from last query processing.
    
    Useful for debugging and understanding agent decisions.
    
    Returns:
        Detailed trace of agent decision steps
    """
    agent = _system_state['rag_agent']
    
    if not agent:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    return {
        'last_trace': agent.get_last_trace(),
        'explanation': agent.explain_decision()
    }


@app.get("/")
async def root() -> Dict[str, str]:
    """API root endpoint."""
    return {
        'name': 'RAG Agent–Based Smart Document Assistant',
        'version': '1.0.0',
        'endpoints': [
            'POST /ingest - Upload documents',
            'POST /query - Process query',
            'GET /health - System health',
            'GET /stats - System statistics',
            'GET /trace - Last decision trace'
        ]
    }


if __name__ == "__main__":
    import uvicorn
    
    print("Starting RAG Agent FastAPI Server...")
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
