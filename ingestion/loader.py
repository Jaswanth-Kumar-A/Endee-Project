"""
Document Loader Module

Handles loading PDF and TXT documents, extracting text, and preparing
documents for chunking. Supports both file systems and document streams.

Author: Jaswanth
"""

import os
from pathlib import Path
from typing import List, Dict, Any
import pdfplumber


class DocumentLoader:
    """
    Loads documents from various formats (PDF, TXT) and extracts text content.
    
    Attributes:
        supported_formats: Tuple of supported file extensions
        
    Design Decision:
        We load entire documents into memory for small-medium datasets.
        For production scale, implement streaming and chunking during load.
    """
    
    SUPPORTED_FORMATS = ('.pdf', '.txt')
    
    def __init__(self):
        """Initialize the document loader."""
        self.loaded_documents: List[Dict[str, Any]] = []
    
    def load_document(self, file_path: str) -> Dict[str, Any]:
        """
        Load a single document from file path.
        
        Args:
            file_path: Path to the document (PDF or TXT)
            
        Returns:
            Dictionary with keys:
                - 'filename': Document name
                - 'content': Extracted text
                - 'source_path': Original file path
                
        Raises:
            ValueError: If file format is not supported
            FileNotFoundError: If file does not exist
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"Document not found: {file_path}")
        
        file_ext = path.suffix.lower()
        if file_ext not in self.SUPPORTED_FORMATS:
            raise ValueError(
                f"Unsupported format: {file_ext}. "
                f"Supported: {self.SUPPORTED_FORMATS}"
            )
        
        # Route to appropriate loader
        if file_ext == '.pdf':
            content = self._load_pdf(file_path)
        else:  # .txt
            content = self._load_txt(file_path)
        
        document = {
            'filename': path.name,
            'content': content,
            'source_path': str(path.absolute()),
            'file_type': file_ext
        }
        
        self.loaded_documents.append(document)
        return document
    
    def load_documents_from_directory(self, directory_path: str) -> List[Dict[str, Any]]:
        """
        Load all supported documents from a directory.
        
        Args:
            directory_path: Path to directory containing documents
            
        Returns:
            List of loaded document dictionaries
        """
        docs = []
        directory = Path(directory_path)
        
        if not directory.is_dir():
            raise NotADirectoryError(f"Not a directory: {directory_path}")
        
        # Recursively find all supported files
        for file_ext in self.SUPPORTED_FORMATS:
            for file_path in directory.rglob(f'*{file_ext}'):
                try:
                    doc = self.load_document(str(file_path))
                    docs.append(doc)
                    print(f"✓ Loaded: {file_path.name}")
                except Exception as e:
                    print(f"✗ Failed to load {file_path.name}: {str(e)}")
        
        return docs
    
    @staticmethod
    def _load_pdf(file_path: str) -> str:
        """
        Extract text from PDF file using pdfplumber.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Extracted text content
        """
        text_content = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    page_text = page.extract_text()
                    if page_text:
                        text_content.append(page_text)
        except Exception as e:
            raise RuntimeError(f"PDF extraction failed: {str(e)}")
        
        return '\n'.join(text_content)
    
    @staticmethod
    def _load_txt(file_path: str) -> str:
        """
        Load text from TXT file with UTF-8 encoding.
        
        Args:
            file_path: Path to TXT file
            
        Returns:
            File content as string
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            # Fallback to latin-1 if UTF-8 fails
            with open(file_path, 'r', encoding='latin-1') as f:
                return f.read()
    
    def get_loaded_documents(self) -> List[Dict[str, Any]]:
        """
        Get list of all loaded documents.
        
        Returns:
            List of document dictionaries
        """
        return self.loaded_documents.copy()
    
    def clear(self):
        """Clear all loaded documents from memory."""
        self.loaded_documents = []


if __name__ == "__main__":
    # Test loader with sample documents
    loader = DocumentLoader()
    print("Document Loader initialized successfully.")
