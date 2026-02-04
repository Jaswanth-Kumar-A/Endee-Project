"""
Language Model (LLM) Module

Handles LLM communication with strict context-grounded response generation.
Supports both Ollama (local) and OpenAI API with identical interface.

Tech Stack Options:
    - Primary: Ollama (LLaMA / Mistral) - local, no dependencies
    - Fallback: OpenAI API (GPT-3.5/4) - when Ollama unavailable

Design Principles:
    - Context-only responses: LLM receives ONLY retrieved context
    - No hallucination: Prompt design prevents making up information
    - Source attribution: All answers include chunk references
    - Provider agnostic: Easy to switch between Ollama and OpenAI

Author: Jaswanth
"""

from typing import Dict, Any, List, Optional
import requests
import json
import os


class LLMConfig:
    """Configuration for LLM behavior."""
    
    def __init__(
        self,
        provider: str = "ollama",
        model: str = "llama2",
        temperature: float = 0.3,
        max_tokens: int = 512,
        ollama_url: str = "http://localhost:11434"
    ):
        """
        Initialize LLM configuration.
        
        Args:
            provider: "ollama" or "openai"
            model: Model identifier (e.g., "llama2", "gpt-3.5-turbo")
            temperature: Sampling temperature (0-1, lower = more deterministic)
            max_tokens: Maximum response length
            ollama_url: Ollama server URL (if using Ollama)
        """
        if provider not in ("ollama", "openai"):
            raise ValueError(f"Unknown provider: {provider}")
        
        if not 0 <= temperature <= 1:
            raise ValueError("temperature must be 0-1")
        
        if max_tokens <= 0:
            raise ValueError("max_tokens must be positive")
        
        self.provider = provider
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.ollama_url = ollama_url


class LLMBase:
    """Abstract base for LLM providers."""
    
    def generate(
        self,
        query: str,
        context_chunks: List[Dict[str, Any]],
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate answer grounded in context chunks.
        
        Args:
            query: User query
            context_chunks: Retrieved document chunks
            **kwargs: Provider-specific options
            
        Returns:
            Dictionary with keys:
                - 'answer': Generated response
                - 'model': Model used
                - 'prompt_used': The actual prompt sent to LLM
                - 'context_chunks_used': Number of chunks in context
                - 'provider': LLM provider
        """
        raise NotImplementedError


class OllamaLLM(LLMBase):
    """
    Ollama LLM Provider (Local LLM Runtime)
    
    Generates responses using local LLM models via Ollama.
    Supports LLaMA, Mistral, and other open models.
    """
    
    def __init__(self, config: LLMConfig):
        """
        Initialize Ollama LLM.
        
        Args:
            config: LLMConfig instance with ollama settings
        """
        if config.provider != "ollama":
            raise ValueError("Config provider must be 'ollama'")
        
        self.config = config
        self._verify_connection()
    
    def _verify_connection(self) -> None:
        """Verify Ollama server is running."""
        try:
            response = requests.get(f"{self.config.ollama_url}/api/tags", timeout=2)
            if response.status_code == 200:
                print(f"✓ Connected to Ollama at {self.config.ollama_url}")
            else:
                raise ConnectionError(f"Ollama returned status {response.status_code}")
        except Exception as e:
            print(f"⚠ Warning: Could not connect to Ollama: {e}")
            print(f"  Make sure Ollama is running: ollama serve")
    
    def generate(
        self,
        query: str,
        context_chunks: List[Dict[str, Any]],
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate answer using Ollama.
        
        Args:
            query: User query
            context_chunks: Retrieved document chunks
            
        Returns:
            Response dictionary
        """
        # Build context string from chunks
        context_text = self._format_context(context_chunks)
        
        # Build prompt - CRITICAL: enforce context-only responses
        prompt = self._build_prompt(query, context_text)
        
        try:
            # Call Ollama API
            response = requests.post(
                f"{self.config.ollama_url}/api/generate",
                json={
                    "model": self.config.model,
                    "prompt": prompt,
                    "temperature": self.config.temperature,
                    "num_predict": self.config.max_tokens,
                    "stream": False
                },
                timeout=30
            )
            
            if response.status_code != 200:
                return self._error_response(
                    f"Ollama error: {response.status_code}"
                )
            
            result = response.json()
            answer = result.get('response', '').strip()
            
            return {
                'answer': answer,
                'model': self.config.model,
                'provider': 'ollama',
                'prompt_used': prompt[:200] + "..." if len(prompt) > 200 else prompt,
                'context_chunks_used': len(context_chunks),
                'success': True
            }
            
        except requests.exceptions.RequestException as e:
            return self._error_response(f"Ollama connection error: {e}")
    
    @staticmethod
    def _format_context(chunks: List[Dict[str, Any]]) -> str:
        """
        Format retrieved chunks into context string.
        
        Args:
            chunks: List of chunk dictionaries
            
        Returns:
            Formatted context string
        """
        if not chunks:
            return "[No relevant context found]"
        
        context_lines = ["--- RETRIEVED CONTEXT ---"]
        for i, chunk in enumerate(chunks, 1):
            doc_name = chunk.get('document_name', 'Unknown')
            chunk_id = chunk.get('chunk_id', 'N/A')
            content = chunk.get('content', '')[:300]  # Truncate for brevity
            
            context_lines.append(
                f"\n[Chunk {i} from {doc_name}]:\n{content}..."
            )
        
        context_lines.append("\n--- END CONTEXT ---\n")
        return '\n'.join(context_lines)
    
    def _build_prompt(self, query: str, context: str) -> str:
        """
        Build prompt that enforces context-only grounding.
        
        CRITICAL: This prompt design prevents hallucination by:
            1. Providing explicit context
            2. Instructing to use ONLY context
            3. Telling model to refuse if not in context
        
        Args:
            query: User query
            context: Formatted context string
            
        Returns:
            Complete prompt string
        """
        prompt = f"""You are a helpful assistant that answers questions ONLY based on provided documents.

INSTRUCTIONS:
1. Answer the user's question ONLY using the information in the provided context
2. If the answer is not in the context, respond with: "I cannot find this information in the provided documents."
3. Always cite which document or chunk your answer comes from
4. Do not make up, assume, or infer information not explicitly in the context
5. Be concise and direct

{context}

User Question: {query}

Answer (based ONLY on the context above):
"""
        return prompt
    
    @staticmethod
    def _error_response(error_msg: str) -> Dict[str, Any]:
        """Create standardized error response."""
        return {
            'answer': f"Error generating answer: {error_msg}",
            'model': 'ollama',
            'provider': 'ollama',
            'success': False,
            'error': error_msg
        }


class OpenAILLM(LLMBase):
    """
    OpenAI LLM Provider (Fallback)
    
    Generates responses using OpenAI API.
    Requires OPENAI_API_KEY environment variable.
    """
    
    def __init__(self, config: LLMConfig):
        """
        Initialize OpenAI LLM.
        
        Args:
            config: LLMConfig instance with OpenAI model
        """
        if config.provider != "openai":
            raise ValueError("Config provider must be 'openai'")
        
        self.config = config
        self.api_key = os.getenv('OPENAI_API_KEY')
        
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")
        
        print(f"✓ OpenAI API configured for model: {config.model}")
    
    def generate(
        self,
        query: str,
        context_chunks: List[Dict[str, Any]],
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate answer using OpenAI API.
        
        Args:
            query: User query
            context_chunks: Retrieved document chunks
            
        Returns:
            Response dictionary
        """
        # Build context string
        context_text = self._format_context(context_chunks)
        
        # Build prompt
        prompt = self._build_prompt(query, context_text)
        
        try:
            # Call OpenAI API
            response = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.config.model,
                    "messages": [
                        {"role": "system", "content": "You are a helpful assistant that answers only based on provided context."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": self.config.temperature,
                    "max_tokens": self.config.max_tokens
                },
                timeout=30
            )
            
            if response.status_code != 200:
                return self._error_response(
                    f"OpenAI error: {response.status_code}"
                )
            
            result = response.json()
            answer = result['choices'][0]['message']['content'].strip()
            
            return {
                'answer': answer,
                'model': self.config.model,
                'provider': 'openai',
                'prompt_used': prompt[:200] + "..." if len(prompt) > 200 else prompt,
                'context_chunks_used': len(context_chunks),
                'success': True
            }
            
        except requests.exceptions.RequestException as e:
            return self._error_response(f"OpenAI connection error: {e}")
    
    @staticmethod
    def _format_context(chunks: List[Dict[str, Any]]) -> str:
        """Format retrieved chunks into context string."""
        if not chunks:
            return "[No relevant context found]"
        
        context_lines = ["--- RETRIEVED CONTEXT ---"]
        for i, chunk in enumerate(chunks, 1):
            doc_name = chunk.get('document_name', 'Unknown')
            content = chunk.get('content', '')[:300]
            
            context_lines.append(
                f"\n[Chunk {i} from {doc_name}]:\n{content}..."
            )
        
        context_lines.append("\n--- END CONTEXT ---\n")
        return '\n'.join(context_lines)
    
    def _build_prompt(self, query: str, context: str) -> str:
        """Build prompt for OpenAI."""
        prompt = f"""Answer the user's question ONLY based on the provided context.

{context}

User Question: {query}

Instructions:
- Answer ONLY using the context above
- If not in context, respond: "I cannot find this information in the provided documents."
- Cite which document your answer comes from
- Do not infer or assume information not explicitly stated

Answer:
"""
        return prompt
    
    @staticmethod
    def _error_response(error_msg: str) -> Dict[str, Any]:
        """Create standardized error response."""
        return {
            'answer': f"Error generating answer: {error_msg}",
            'model': 'gpt',
            'provider': 'openai',
            'success': False,
            'error': error_msg
        }


class LLMFactory:
    """Factory for creating LLM instances."""
    
    @staticmethod
    def create_llm(config: LLMConfig) -> LLMBase:
        """
        Create LLM instance based on configuration.
        
        Args:
            config: LLMConfig instance
            
        Returns:
            LLMBase subclass instance
        """
        if config.provider == "ollama":
            return OllamaLLM(config)
        elif config.provider == "openai":
            return OpenAILLM(config)
        else:
            raise ValueError(f"Unknown LLM provider: {config.provider}")


class GenerationPipeline:
    """
    End-to-end generation pipeline.
    
    Orchestrates LLM selection and response generation.
    """
    
    def __init__(self, llm_config: Optional[LLMConfig] = None):
        """
        Initialize generation pipeline.
        
        Args:
            llm_config: LLMConfig instance (uses defaults if None)
        """
        if llm_config is None:
            llm_config = LLMConfig(provider="ollama", model="llama2")
        
        try:
            self.llm = LLMFactory.create_llm(llm_config)
            self.config = llm_config
        except Exception as e:
            print(f"⚠ LLM initialization failed: {e}")
            # Fallback to OpenAI if Ollama fails
            try:
                fallback_config = LLMConfig(provider="openai")
                self.llm = LLMFactory.create_llm(fallback_config)
                self.config = fallback_config
                print("✓ Falling back to OpenAI API")
            except Exception as e2:
                raise RuntimeError(f"No LLM provider available: {e}, {e2}")
    
    def generate(
        self,
        query: str,
        context_chunks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate answer with context.
        
        Args:
            query: User query
            context_chunks: Retrieved document chunks
            
        Returns:
            Generation response with answer and metadata
        """
        return self.llm.generate(query, context_chunks)


if __name__ == "__main__":
    print("LLM module initialized successfully.")
    config = LLMConfig(provider="ollama", model="llama2")
    print(f"Default config: {config.provider}/{config.model}")
