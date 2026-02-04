"""
Retrieval Module

Handles semantic search using the vector store. Provides clean API
for retrieving relevant document chunks in response to user queries.

Responsibilities:
    - Query embedding generation
    - Vector similarity search
    - Result ranking and filtering
    - Metadata extraction

Author: Jaswanth
"""

from typing import List, Dict, Any, Optional
from ingestion.embed_store import EmbeddingPipeline


class RetrieverConfig:
    """Configuration for retrieval behavior."""
    
    def __init__(
        self,
        top_k: int = 5,
        similarity_threshold: float = 0.3,
        include_metadata: bool = True
    ):
        """
        Initialize retriever configuration.
        
        Args:
            top_k: Number of results to retrieve
            similarity_threshold: Minimum similarity score (0-1)
            include_metadata: Whether to include chunk metadata
        """
        if not 0 < top_k <= 20:
            raise ValueError("top_k must be between 1 and 20")
        if not 0 <= similarity_threshold <= 1:
            raise ValueError("similarity_threshold must be between 0 and 1")
        
        self.top_k = top_k
        self.similarity_threshold = similarity_threshold
        self.include_metadata = include_metadata


class SemanticRetriever:
    """
    Retrieves semantically similar document chunks using vector search.
    
    Design Decisions:
        1. Threshold-based filtering removes low-relevance results
        2. Metadata always available for source attribution
        3. Clean separation from embedding/storage layers
    """
    
    def __init__(
        self,
        embedding_pipeline: EmbeddingPipeline,
        config: Optional[RetrieverConfig] = None
    ):
        """
        Initialize semantic retriever.
        
        Args:
            embedding_pipeline: EmbeddingPipeline instance
            config: RetrieverConfig instance (uses defaults if None)
        """
        self.pipeline = embedding_pipeline
        self.config = config or RetrieverConfig()
    
    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        threshold: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Retrieve relevant chunks for a query.
        
        Args:
            query: User query string
            top_k: Override config top_k (optional)
            threshold: Override config threshold (optional)
            
        Returns:
            Dictionary with keys:
                - 'query': Original query
                - 'chunks': List of retrieved chunks
                - 'num_results': Number of results returned
                - 'retrieval_success': Boolean indicating if results found
                
        Result Format for Each Chunk:
            - 'chunk_id': Unique identifier
            - 'content': Chunk text
            - 'similarity': Cosine similarity score (0-1)
            - 'document_name': Source document
            - 'chunk_index': Position in document
            - 'source_path': File path
        
        Design Decision:
            Return comprehensive metadata to support agent decision-making
            and source attribution.
        """
        top_k = top_k or self.config.top_k
        threshold = threshold if threshold is not None else self.config.similarity_threshold
        
        try:
            # Search vector store
            results = self.pipeline.search(query, top_k=top_k)
            
            # Filter by similarity threshold
            filtered_results = [
                r for r in results
                if r['similarity'] >= threshold
            ]
            
            # Format response
            retrieval_response = {
                'query': query,
                'chunks': filtered_results,
                'num_results': len(filtered_results),
                'retrieval_success': len(filtered_results) > 0,
                'threshold_applied': threshold,
                'top_k_requested': top_k
            }
            
            return retrieval_response
            
        except Exception as e:
            # Return error response structure
            return {
                'query': query,
                'chunks': [],
                'num_results': 0,
                'retrieval_success': False,
                'error': str(e)
            }
    
    def retrieve_with_scores(
        self,
        query: str,
        top_k: Optional[int] = None
    ) -> List[tuple]:
        """
        Retrieve results with similarity scores (internal use).
        
        Args:
            query: User query string
            top_k: Number of results
            
        Returns:
            List of (chunk_dict, similarity_score) tuples
        """
        top_k = top_k or self.config.top_k
        results = self.pipeline.search(query, top_k=top_k)
        
        return [
            (result, result['similarity'])
            for result in results
        ]
    
    def batch_retrieve(
        self,
        queries: List[str],
        top_k: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve results for multiple queries.
        
        Args:
            queries: List of query strings
            top_k: Number of results per query
            
        Returns:
            List of retrieval responses
        """
        return [self.retrieve(q, top_k=top_k) for q in queries]
    
    def update_config(self, **kwargs) -> None:
        """
        Update retriever configuration.
        
        Args:
            **kwargs: Configuration parameters to update
                - top_k: New top_k value
                - similarity_threshold: New threshold
                - include_metadata: New metadata flag
        """
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
            else:
                raise ValueError(f"Unknown config parameter: {key}")


class RetrievalMetrics:
    """
    Utilities for analyzing retrieval quality.
    
    Note: For production, integrate with evaluation framework.
    """
    
    @staticmethod
    def analyze_retrieval_response(response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze retrieval response for quality metrics.
        
        Args:
            response: Retrieval response dictionary
            
        Returns:
            Metrics dictionary
        """
        chunks = response.get('chunks', [])
        
        if not chunks:
            return {
                'num_results': 0,
                'avg_similarity': 0.0,
                'max_similarity': 0.0,
                'min_similarity': 0.0
            }
        
        similarities = [c['similarity'] for c in chunks]
        
        return {
            'num_results': len(chunks),
            'avg_similarity': sum(similarities) / len(similarities),
            'max_similarity': max(similarities),
            'min_similarity': min(similarities),
            'retrieval_success': response.get('retrieval_success', False)
        }


if __name__ == "__main__":
    print("Retrieval module initialized successfully.")
