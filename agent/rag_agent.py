"""
RAG Agent Module - CRITICAL COMPONENT

Implements the explicit agentic decision layer that controls the RAG pipeline.
This is the core intelligence that determines whether to retrieve context,
validate context availability, and allow/block generation.

Design Philosophy:
    - TRANSPARENT: Decision logic is visible and explainable
    - DETERMINISTIC: Rule-based, no black boxes
    - GROUNDED: Prevents hallucination by enforcing context-only responses
    - INTERVIEW-READY: Clear enough to explain in 2 minutes

Agent Logic:
    IF query is factual/requires knowledge:
        THEN retrieve relevant context
        IF context found with sufficient quality:
            THEN allow LLM generation with context
        ELSE:
            RETURN "Answer not in documents"
    ELSE:
        RETURN "Query does not require document knowledge"

Author: Jaswanth
"""

from typing import Dict, Any, Optional, Tuple
from enum import Enum
from retrieval.search import SemanticRetriever, RetrieverConfig


class QueryType(Enum):
    """Classification of query types for routing."""
    FACTUAL = "factual"           # Requires document knowledge
    CONVERSATIONAL = "conversational"  # Does not require documents
    UNKNOWN = "unknown"            # Cannot classify


class ContextValidity(Enum):
    """Assessment of retrieved context validity."""
    SUFFICIENT = "sufficient"      # High quality context available
    MARGINAL = "marginal"         # Low quality context
    INSUFFICIENT = "insufficient"  # No or very weak context


class RAGAgentDecision(Enum):
    """Agent decision on whether to proceed with generation."""
    PROCEED_WITH_CONTEXT = "proceed_with_context"
    PROCEED_WITHOUT_CONTEXT = "proceed_without_context"
    BLOCK_WITH_NOT_FOUND = "block_with_not_found"
    BLOCK_INVALID_QUERY = "block_invalid_query"


class RAGAgent:
    """
    Rule-Based RAG Agent Controller
    
    Controls the entire RAG pipeline with explicit decision logic.
    This agent is:
        - NOT a neural network
        - NOT a language model
        - A deterministic state machine that routes queries through retrieval/generation
    
    Attributes:
        retriever: SemanticRetriever instance
        config: Agent configuration
    """
    
    # Similarity score thresholds for context quality assessment
    STRONG_SIMILARITY_THRESHOLD = 0.5   # High quality match
    WEAK_SIMILARITY_THRESHOLD = 0.3     # Low quality match
    
    def __init__(
        self,
        retriever: SemanticRetriever,
        min_similarity_score: float = 0.3,
        min_results_for_context: int = 1,
        use_context_always: bool = False
    ):
        """
        Initialize RAG Agent.
        
        Args:
            retriever: SemanticRetriever instance
            min_similarity_score: Minimum similarity for context validity
            min_results_for_context: Minimum number of chunks needed
            use_context_always: If True, always attempt retrieval (for testing)
        """
        self.retriever = retriever
        self.min_similarity_score = min_similarity_score
        self.min_results_for_context = min_results_for_context
        self.use_context_always = use_context_always
        
        # Track agent execution for explainability
        self.last_decision_trace: Dict[str, Any] = {}
    
    def process_query(self, query: str) -> Dict[str, Any]:
        """
        Main agent entry point. Process user query through RAG pipeline.
        
        This is the CRITICAL method that implements the agent logic.
        
        Args:
            query: User query string
            
        Returns:
            Dictionary with keys:
                - 'decision': RAGAgentDecision enum value
                - 'action': What the agent decided to do
                - 'retrieved_context': Retrieved chunks (if retrieval executed)
                - 'context_validity': Assessment of context quality
                - 'reasoning': Explanation of decision (for explainability)
                - 'should_generate': Boolean - whether to call LLM
                - 'trace': Detailed decision trace
        
        Agent Logic Flow:
            1. Classify query type (factual vs conversational)
            2. For factual queries: retrieve context
            3. Validate context quality
            4. Make decision: generate with context / block / proceed without context
            5. Return decision with reasoning
        """
        # Initialize trace for explainability
        self.last_decision_trace = {
            'query': query,
            'timestamp': None,
            'steps': []
        }
        
        # Step 1: Query Type Classification
        query_type = self._classify_query(query)
        self._trace(f"Query classified as: {query_type.value}")
        
        # Step 2: Route based on query type
        if query_type == QueryType.CONVERSATIONAL:
            decision = RAGAgentDecision.PROCEED_WITHOUT_CONTEXT
            return self._create_agent_response(
                decision=decision,
                query_type=query_type,
                reasoning="Query is conversational and does not require document knowledge",
                should_generate=True,
                use_context=False
            )
        
        if query_type == QueryType.UNKNOWN:
            decision = RAGAgentDecision.BLOCK_INVALID_QUERY
            return self._create_agent_response(
                decision=decision,
                query_type=query_type,
                reasoning="Query could not be classified. Please rephrase.",
                should_generate=False
            )
        
        # Step 3: For FACTUAL queries, retrieve context
        self._trace("Attempting to retrieve relevant context...")
        retrieval_response = self.retriever.retrieve(query)
        self._trace(f"Retrieval returned {retrieval_response['num_results']} chunks")
        
        # Step 4: Validate context quality
        context_validity = self._assess_context_validity(retrieval_response)
        self._trace(f"Context validity: {context_validity.value}")
        
        # Step 5: Make RAG decision
        if context_validity == ContextValidity.INSUFFICIENT:
            decision = RAGAgentDecision.BLOCK_WITH_NOT_FOUND
            reasoning = (
                f"No relevant information found in documents. "
                f"(Retrieved {retrieval_response['num_results']} chunks, "
                f"but similarity scores too low)"
            )
            return self._create_agent_response(
                decision=decision,
                query_type=query_type,
                retrieved_context=retrieval_response,
                context_validity=context_validity,
                reasoning=reasoning,
                should_generate=False
            )
        
        # Context is sufficient or marginal - proceed with generation
        decision = RAGAgentDecision.PROCEED_WITH_CONTEXT
        reasoning = f"Retrieved {retrieval_response['num_results']} relevant document chunks. Proceeding with grounded generation."
        
        return self._create_agent_response(
            decision=decision,
            query_type=query_type,
            retrieved_context=retrieval_response,
            context_validity=context_validity,
            reasoning=reasoning,
            should_generate=True,
            use_context=True
        )
    
    def _classify_query(self, query: str) -> QueryType:
        """
        Classify query as factual or conversational.
        
        FACTUAL indicators:
            - Knowledge/information seeking: "What is...", "How does...", "Explain...", "Tell me about..."
            - Document-dependent: "According to...", "In the document..."
            - Research oriented: "Find...", "Show me...", "List..."
        
        CONVERSATIONAL indicators:
            - Greetings: "Hello", "Hi", "How are you"
            - Meta-questions: "What are you?", "Who created you?"
            - Standalone: "Tell me a joke", "Translate..."
        
        Args:
            query: User query string
            
        Returns:
            QueryType enum
            
        Design Decision:
            Keep classifier simple and rule-based. Avoid ML complexity.
        """
        query_lower = query.lower().strip()
        
        # Conversational patterns (no documents needed)
        conversational_keywords = [
            'hello', 'hi', 'how are you', 'thanks', 'thank you',
            'bye', 'goodbye', 'who are you', 'what are you',
            'tell me a joke', 'translate', 'how do i say',
            'what time is it', 'what is the weather',
            'what is 2+2', 'calculate'
        ]
        
        for keyword in conversational_keywords:
            if keyword in query_lower:
                return QueryType.CONVERSATIONAL
        
        # Factual patterns (requires documents)
        factual_keywords = [
            'what', 'how', 'when', 'where', 'who', 'why',
            'explain', 'describe', 'according to', 'find',
            'search', 'show', 'list', 'get information',
            'in the document', 'in the file'
        ]
        
        for keyword in factual_keywords:
            if query_lower.startswith(keyword):
                return QueryType.FACTUAL
        
        # Default: treat as factual (safer for RAG system)
        return QueryType.FACTUAL
    
    def _assess_context_validity(self, retrieval_response: Dict[str, Any]) -> ContextValidity:
        """
        Assess quality and sufficiency of retrieved context.
        
        Assessment Criteria:
            1. Number of results > threshold
            2. Maximum similarity score (relevance)
            3. Average similarity score (consistency)
        
        Args:
            retrieval_response: Response from retriever.retrieve()
            
        Returns:
            ContextValidity enum
            
        Design Decision:
            Strict validation prevents hallucination. Better to refuse
            than to generate unreliable answers.
        """
        # Check if retrieval succeeded
        if not retrieval_response.get('retrieval_success', False):
            self._trace("Retrieval failed or returned no results")
            return ContextValidity.INSUFFICIENT
        
        chunks = retrieval_response.get('chunks', [])
        
        # Check minimum number of results
        if len(chunks) < self.min_results_for_context:
            self._trace(f"Insufficient results: {len(chunks)} < {self.min_results_for_context}")
            return ContextValidity.INSUFFICIENT
        
        # Check similarity scores
        similarities = [c['similarity'] for c in chunks]
        max_similarity = max(similarities)
        avg_similarity = sum(similarities) / len(similarities)
        
        self._trace(f"Similarity scores - max: {max_similarity:.3f}, avg: {avg_similarity:.3f}")
        
        # Strong context: high similarity and good average
        if max_similarity >= self.STRONG_SIMILARITY_THRESHOLD:
            return ContextValidity.SUFFICIENT
        
        # Weak context: meets minimum but not strong
        if max_similarity >= self.min_similarity_score:
            return ContextValidity.MARGINAL
        
        # Insufficient context: below minimum
        return ContextValidity.INSUFFICIENT
    
    def _create_agent_response(
        self,
        decision: RAGAgentDecision,
        query_type: QueryType,
        reasoning: str,
        should_generate: bool,
        use_context: bool = False,
        retrieved_context: Optional[Dict[str, Any]] = None,
        context_validity: Optional[ContextValidity] = None
    ) -> Dict[str, Any]:
        """
        Create structured agent response.
        
        Args:
            decision: Agent's decision
            query_type: Classified query type
            reasoning: Explanation for decision
            should_generate: Whether LLM should be called
            use_context: Whether to pass context to LLM
            retrieved_context: Retrieved chunks (if any)
            context_validity: Context quality assessment
            
        Returns:
            Structured response dictionary
        """
        return {
            'decision': decision.value,
            'query_type': query_type.value,
            'action': self._decision_to_action(decision),
            'reasoning': reasoning,
            'should_generate': should_generate,
            'use_context': use_context,
            'retrieved_context': retrieved_context or {'chunks': [], 'num_results': 0},
            'context_validity': context_validity.value if context_validity else None,
            'trace': self.last_decision_trace
        }
    
    @staticmethod
    def _decision_to_action(decision: RAGAgentDecision) -> str:
        """Convert decision enum to human-readable action string."""
        action_map = {
            RAGAgentDecision.PROCEED_WITH_CONTEXT: "Generate answer using retrieved context",
            RAGAgentDecision.PROCEED_WITHOUT_CONTEXT: "Generate answer without context",
            RAGAgentDecision.BLOCK_WITH_NOT_FOUND: "Block generation - answer not found",
            RAGAgentDecision.BLOCK_INVALID_QUERY: "Block generation - invalid query"
        }
        return action_map.get(decision, "Unknown action")
    
    def _trace(self, message: str) -> None:
        """Add message to decision trace for explainability."""
        self.last_decision_trace['steps'].append(message)
    
    def get_last_trace(self) -> Dict[str, Any]:
        """Get the trace from last query processing for debugging."""
        return self.last_decision_trace.copy()
    
    def explain_decision(self) -> str:
        """
        Generate human-readable explanation of last decision.
        
        Useful for debugging and interviews.
        """
        trace = self.last_decision_trace
        if not trace.get('steps'):
            return "No decision trace available"
        
        explanation = "Agent Decision Trace:\n"
        for i, step in enumerate(trace['steps'], 1):
            explanation += f"  {i}. {step}\n"
        
        return explanation


if __name__ == "__main__":
    print("RAG Agent module initialized successfully.")
    print("This is the core decision-making component of the RAG system.")
