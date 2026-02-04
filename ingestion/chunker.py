"""
Document Chunker Module

Splits documents into overlapping semantic chunks and generates metadata.
Implements sliding window chunking with configurable token sizes.

Chunking Strategy:
    - Chunk size: 300-400 tokens (per Tech Stack spec)
    - Overlap: 20-30% to preserve context continuity
    - Preserves paragraph boundaries when possible

Author: Jaswanth
"""

from typing import List, Dict, Any
import nltk
from nltk.tokenize import sent_tokenize

# Download NLTK data for tokenization (run once)
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt', quiet=True)


class DocumentChunker:
    """
    Splits documents into overlapping chunks while preserving semantic meaning.
    
    Attributes:
        chunk_size: Target tokens per chunk (300-400 as per spec)
        overlap_ratio: Overlap percentage (20-30% as per spec)
        
    Design Decision:
        Use sentence-level tokenization for better semantic preservation
        than naive character splitting. Token approximation uses word count.
    """
    
    # Token approximation: ~1 word ≈ 1.3 tokens (conservative estimate)
    TOKENS_PER_WORD = 1.3
    
    def __init__(
        self,
        chunk_size: int = 350,
        overlap_ratio: float = 0.25,
        min_chunk_size: int = 50
    ):
        """
        Initialize the document chunker.
        
        Args:
            chunk_size: Target number of tokens per chunk (default: 350)
            overlap_ratio: Overlap as fraction (default: 0.25 = 25%)
            min_chunk_size: Minimum chunk size in tokens (default: 50)
        """
        if not 300 <= chunk_size <= 400:
            raise ValueError(
                f"chunk_size must be 300-400 tokens (per Tech Stack). Got: {chunk_size}"
            )
        if not 0.2 <= overlap_ratio <= 0.3:
            raise ValueError(
                f"overlap_ratio must be 0.2-0.3 (per Tech Stack). Got: {overlap_ratio}"
            )
        
        self.chunk_size = chunk_size
        self.overlap_ratio = overlap_ratio
        self.min_chunk_size = min_chunk_size
        self.chunks: List[Dict[str, Any]] = []
    
    def chunk_document(
        self,
        document: Dict[str, Any],
        doc_id: str = None
    ) -> List[Dict[str, Any]]:
        """
        Split a document into overlapping chunks with metadata.
        
        Args:
            document: Dictionary with 'content', 'filename', etc.
            doc_id: Optional unique identifier for the document
            
        Returns:
            List of chunk dictionaries with keys:
                - 'chunk_id': Unique chunk identifier
                - 'content': Chunk text
                - 'tokens': Token count estimate
                - 'chunk_index': Position in document
                - 'document_name': Source document
                - 'document_id': Document identifier
        """
        content = document['content']
        filename = document['filename']
        doc_id = doc_id or filename
        
        # Split into sentences for semantic preservation
        sentences = self._split_into_sentences(content)
        
        # Group sentences into chunks with overlap
        chunks = self._create_overlapping_chunks(sentences)
        
        # Create chunk metadata
        chunk_list = []
        for idx, chunk_text in enumerate(chunks):
            chunk_dict = {
                'chunk_id': f"{doc_id}_chunk_{idx}",
                'content': chunk_text,
                'tokens': int(len(chunk_text.split()) * self.TOKENS_PER_WORD),
                'chunk_index': idx,
                'document_name': filename,
                'document_id': doc_id,
                'source_path': document.get('source_path', '')
            }
            chunk_list.append(chunk_dict)
        
        self.chunks.extend(chunk_list)
        return chunk_list
    
    def chunk_multiple_documents(
        self,
        documents: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Chunk multiple documents and return all chunks.
        
        Args:
            documents: List of document dictionaries
            
        Returns:
            Flattened list of all chunks
        """
        all_chunks = []
        for doc_idx, doc in enumerate(documents):
            doc_id = f"doc_{doc_idx}"
            chunks = self.chunk_document(doc, doc_id)
            all_chunks.extend(chunks)
        
        return all_chunks
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences using NLTK sentence tokenizer.
        
        Args:
            text: Document text
            
        Returns:
            List of sentences
        """
        try:
            sentences = sent_tokenize(text)
            # Clean up empty strings
            return [s.strip() for s in sentences if s.strip()]
        except Exception as e:
            # Fallback to simple period-based splitting
            print(f"Warning: Sentence tokenization failed: {e}. Using fallback.")
            return [s.strip() for s in text.split('.') if s.strip()]
    
    def _create_overlapping_chunks(self, sentences: List[str]) -> List[str]:
        """
        Create overlapping chunks from sentences with specified size and overlap.
        
        Algorithm:
            1. Accumulate sentences until chunk_size reached
            2. Create chunk
            3. Overlap: Keep last N sentences for next chunk
            4. Continue until all sentences processed
            
        Args:
            sentences: List of sentences
            
        Returns:
            List of chunk strings
        """
        if not sentences:
            return []
        
        chunks = []
        chunk_start_idx = 0
        
        while chunk_start_idx < len(sentences):
            # Accumulate sentences for this chunk
            chunk_tokens = 0
            chunk_end_idx = chunk_start_idx
            
            while (chunk_end_idx < len(sentences) and
                   chunk_tokens < self.chunk_size):
                sentence = sentences[chunk_end_idx]
                tokens = int(len(sentence.split()) * self.TOKENS_PER_WORD)
                chunk_tokens += tokens
                chunk_end_idx += 1
            
            # Ensure minimum chunk size
            if chunk_tokens < self.min_chunk_size and chunk_end_idx < len(sentences):
                chunk_end_idx += 1
            
            # Create chunk from sentences
            chunk_text = ' '.join(sentences[chunk_start_idx:chunk_end_idx])
            chunks.append(chunk_text)
            
            # Calculate overlap: move start index forward while keeping last N sentences
            overlap_sentences = int(
                (chunk_end_idx - chunk_start_idx) * self.overlap_ratio
            )
            chunk_start_idx = max(
                chunk_start_idx + 1,  # At least move forward 1
                chunk_end_idx - overlap_sentences
            )
        
        return chunks
    
    def get_chunks(self) -> List[Dict[str, Any]]:
        """
        Get all created chunks.
        
        Returns:
            List of chunk dictionaries
        """
        return self.chunks.copy()
    
    def clear(self):
        """Clear all chunks from memory."""
        self.chunks = []
    
    def get_chunk_stats(self) -> Dict[str, Any]:
        """
        Get statistics about created chunks.
        
        Returns:
            Dictionary with chunk statistics
        """
        if not self.chunks:
            return {'total_chunks': 0}
        
        token_counts = [c['tokens'] for c in self.chunks]
        
        return {
            'total_chunks': len(self.chunks),
            'avg_tokens': sum(token_counts) / len(token_counts),
            'min_tokens': min(token_counts),
            'max_tokens': max(token_counts),
            'total_tokens': sum(token_counts)
        }


if __name__ == "__main__":
    chunker = DocumentChunker()
    print("Document Chunker initialized successfully.")
    print(f"Config: chunk_size={chunker.chunk_size}, overlap={chunker.overlap_ratio}")
