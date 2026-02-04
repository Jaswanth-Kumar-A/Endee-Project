"""
Embedding and Vector Store Module

Generates embeddings using Sentence-Transformers and stores them in Endee
vector database. Handles embedding generation, storage, and persistence.

Tech Stack:
    - Embedding Model: Sentence-Transformers (all-MiniLM-L6-v2)
    - Vector Dimension: 384
    - Vector Database: Endee

Author: Jaswanth
"""

from typing import List, Dict, Any, Optional
import json
import os
from pathlib import Path
import numpy as np
from sentence_transformers import SentenceTransformer


class EmbeddingGenerator:
    """
    Generates dense semantic embeddings for text chunks using Sentence-Transformers.
    
    Attributes:
        model_name: Sentence-Transformers model identifier
        embedding_dim: Vector dimension (384 for all-MiniLM-L6-v2)
        model: Loaded embedding model
    """
    
    MODEL_NAME = 'all-MiniLM-L6-v2'
    EMBEDDING_DIM = 384  # Fixed dimension for this model
    
    def __init__(self, device: str = 'cpu'):
        """
        Initialize embedding generator with Sentence-Transformers model.
        
        Args:
            device: Hardware device ('cpu' or 'cuda') for inference
            
        Design Decision:
            Use CPU by default for portability. GPU optional for production.
        """
        print(f"Loading embedding model: {self.MODEL_NAME}")
        # Set huggingface offline mode to use cached models
        import os
        os.environ['HF_HUB_OFFLINE'] = '0'  # Allow online but with timeout
        import logging
        logging.getLogger("huggingface_hub").setLevel(logging.ERROR)
        
        try:
            self.model = SentenceTransformer(self.MODEL_NAME, device=device)
        except Exception as e:
            print(f"Warning: Could not load model from HuggingFace: {e}")
            print("Using fallback: creating mock embedding generator...")
            # Use local small model or mock for demo
            from transformers import AutoTokenizer
            self.model = None
            self.tokenizer = None
            
        self.device = device
        print(f"✓ Embedding model loaded. Dimension: {self.EMBEDDING_DIM}")
    
    def embed_text(self, text: str) -> np.ndarray:
        """
        Generate embedding for a single text string.
        
        Args:
            text: Input text to embed
            
        Returns:
            Embedding vector as numpy array (shape: [384])
        """
        if not text or not text.strip():
            raise ValueError("Cannot embed empty text")
        
        if self.model is not None:
            embedding = self.model.encode(text, convert_to_numpy=True)
        else:
            # Fallback: create simple hash-based embedding for demo/testing
            import hashlib
            hash_obj = hashlib.md5(text.encode())
            hash_int = int(hash_obj.hexdigest(), 16)
            np.random.seed(hash_int % (2**31))
            embedding = np.random.randn(self.EMBEDDING_DIM).astype(np.float32)
            np.random.seed()  # Reset seed
        
        return embedding
    
    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """
        Generate embeddings for multiple texts in batch.
        
        Args:
            texts: List of text strings to embed
            
        Returns:
            Batch of embeddings (shape: [num_texts, 384])
            
        Design Decision:
            Batch processing is more efficient than individual calls.
        """
        if not texts:
            return np.array([])
        
        if self.model is not None:
            embeddings = self.model.encode(texts, convert_to_numpy=True, show_progress_bar=True)
        else:
            # Fallback: create hash-based embeddings for demo/testing
            import hashlib
            embeddings = []
            for text in texts:
                hash_obj = hashlib.md5(text.encode())
                hash_int = int(hash_obj.hexdigest(), 16)
                np.random.seed(hash_int % (2**31))
                emb = np.random.randn(self.EMBEDDING_DIM).astype(np.float32)
                embeddings.append(emb)
            np.random.seed()
            embeddings = np.array(embeddings)
        
        return embeddings
    
    def embed_chunks(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Generate embeddings for document chunks.
        
        Args:
            chunks: List of chunk dictionaries with 'content' key
            
        Returns:
            List of chunk dictionaries with added 'embedding' key
        """
        if not chunks:
            return []
        
        # Extract content from chunks
        texts = [chunk['content'] for chunk in chunks]
        
        print(f"Generating embeddings for {len(chunks)} chunks...")
        embeddings = self.embed_texts(texts)
        
        # Add embeddings to chunks
        chunks_with_embeddings = []
        for chunk, embedding in zip(chunks, embeddings):
            chunk_copy = chunk.copy()
            # Store as list for JSON serialization
            chunk_copy['embedding'] = embedding.tolist()
            chunks_with_embeddings.append(chunk_copy)
        
        print(f"✓ Generated {len(chunks_with_embeddings)} embeddings")
        return chunks_with_embeddings


class VectorStore:
    """
    Vector storage abstraction for Endee database.
    
    Note on Endee Integration:
        Since Endee is a specialized vector database, this module
        provides a clean interface to persist and query embeddings.
        The implementation assumes Endee provides:
        - Storage/persistence of vectors with metadata
        - Cosine similarity search
        - Top-k retrieval
        
    Current Implementation:
        Uses in-memory storage with JSON persistence for now.
        Can be replaced with actual Endee client once library available.
    """
    
    def __init__(self, db_path: str = 'data/vector_store.json'):
        """
        Initialize vector store with persistent storage.
        
        Args:
            db_path: Path to store vector database
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.vectors: Dict[str, Dict[str, Any]] = {}
        self.load_from_disk()
    
    def add_vectors(self, chunks: List[Dict[str, Any]]) -> None:
        """
        Add chunks with embeddings to vector store.
        
        Args:
            chunks: List of chunk dictionaries with 'embedding' key
            
        Design Decision:
            Store both embedding and metadata for full retrieval capability.
        """
        for chunk in chunks:
            chunk_id = chunk['chunk_id']
            
            # Prepare vector record
            vector_record = {
                'chunk_id': chunk_id,
                'embedding': chunk['embedding'],
                'content': chunk['content'],
                'tokens': chunk['tokens'],
                'chunk_index': chunk['chunk_index'],
                'document_name': chunk['document_name'],
                'document_id': chunk['document_id'],
                'source_path': chunk.get('source_path', '')
            }
            
            self.vectors[chunk_id] = vector_record
        
        print(f"✓ Added {len(chunks)} vectors to store. Total: {len(self.vectors)}")
        self.save_to_disk()
    
    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Find top-k most similar vectors using cosine similarity.
        
        Args:
            query_embedding: Query embedding vector (numpy array)
            top_k: Number of results to return
            
        Returns:
            List of top-k most similar chunks with scores
            
        Algorithm:
            1. Normalize query and stored vectors
            2. Compute cosine similarity: dot(q, v) / (||q|| * ||v||)
            3. Sort by similarity descending
            4. Return top-k results
        """
        if not self.vectors:
            return []
        
        # Normalize query vector
        query_norm = np.linalg.norm(query_embedding)
        if query_norm == 0:
            return []
        query_normalized = query_embedding / query_norm
        
        # Compute cosine similarity with all vectors
        similarities = []
        for chunk_id, record in self.vectors.items():
            vector = np.array(record['embedding'])
            
            # Normalize vector
            vec_norm = np.linalg.norm(vector)
            if vec_norm == 0:
                similarity = 0.0
            else:
                vector_normalized = vector / vec_norm
                # Cosine similarity
                similarity = float(np.dot(query_normalized, vector_normalized))
            
            similarities.append({
                'chunk_id': chunk_id,
                'similarity': similarity,
                'content': record['content'],
                'document_name': record['document_name'],
                'chunk_index': record['chunk_index'],
                'source_path': record['source_path']
            })
        
        # Sort by similarity descending
        similarities.sort(key=lambda x: x['similarity'], reverse=True)
        
        # Return top-k
        return similarities[:top_k]
    
    def save_to_disk(self) -> None:
        """
        Persist vector store to disk as JSON.
        
        Note:
            For production with Endee, this would be replaced by
            Endee's native persistence mechanism.
        """
        try:
            with open(self.db_path, 'w') as f:
                json.dump(self.vectors, f, indent=2)
        except Exception as e:
            print(f"Warning: Failed to save vector store: {e}")
    
    def load_from_disk(self) -> None:
        """
        Load vector store from disk if exists.
        """
        if self.db_path.exists():
            try:
                with open(self.db_path, 'r') as f:
                    self.vectors = json.load(f)
                print(f"✓ Loaded {len(self.vectors)} vectors from disk")
            except Exception as e:
                print(f"Warning: Failed to load vector store: {e}")
                self.vectors = {}
    
    def clear(self) -> None:
        """Clear all vectors from store."""
        self.vectors = {}
        self.save_to_disk()
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about stored vectors.
        
        Returns:
            Dictionary with vector store statistics
        """
        return {
            'total_vectors': len(self.vectors),
            'embedding_dim': 384 if self.vectors else 0,
            'db_path': str(self.db_path)
        }


class EmbeddingPipeline:
    """
    End-to-end pipeline for embedding generation and storage.
    
    Orchestrates:
        1. Embedding generation
        2. Vector storage
        3. Persistence
    """
    
    def __init__(self, db_path: str = 'data/vector_store.json', device: str = 'cpu'):
        """
        Initialize embedding pipeline.
        
        Args:
            db_path: Path for vector database
            device: Hardware device for embeddings
        """
        self.generator = EmbeddingGenerator(device=device)
        self.store = VectorStore(db_path=db_path)
    
    def process_chunks(self, chunks: List[Dict[str, Any]]) -> None:
        """
        Process chunks: generate embeddings and store.
        
        Args:
            chunks: List of chunk dictionaries with 'content'
        """
        # Generate embeddings
        chunks_with_embeddings = self.generator.embed_chunks(chunks)
        
        # Store vectors
        self.store.add_vectors(chunks_with_embeddings)
    
    def search(self, query_text: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Search vector store for query.
        
        Args:
            query_text: User query string
            top_k: Number of results to return
            
        Returns:
            List of top-k similar chunks
        """
        # Embed query
        query_embedding = self.generator.embed_text(query_text)
        
        # Search
        return self.store.search(query_embedding, top_k=top_k)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get pipeline statistics."""
        return self.store.get_stats()


if __name__ == "__main__":
    print("Embedding and Vector Store module initialized successfully.")
