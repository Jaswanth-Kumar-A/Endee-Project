"""
Example usage and integration test for RAG Agent system.

Demonstrates:
1. Document loading and chunking
2. Embedding generation and storage
3. Semantic retrieval
4. RAG agent decision logic
5. LLM generation
"""

from pathlib import Path
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from ingestion.loader import DocumentLoader
from ingestion.chunker import DocumentChunker
from ingestion.embed_store import EmbeddingPipeline
from retrieval.search import SemanticRetriever, RetrieverConfig
from agent.rag_agent import RAGAgent
from generation.llm import LLMConfig, GenerationPipeline


def example_full_pipeline():
    """
    Complete end-to-end example of RAG system.
    """
    print("="*80)
    print("RAG Agent System - Full Pipeline Example")
    print("="*80)
    
    # Step 1: Create sample document
    print("\n[Step 1] Creating sample document...")
    sample_content = """
    Machine Learning Fundamentals
    
    Machine learning is a subset of artificial intelligence that enables 
    systems to learn and improve from experience without being explicitly programmed.
    
    Types of Machine Learning:
    1. Supervised Learning: Learn from labeled data
    2. Unsupervised Learning: Find patterns in unlabeled data
    3. Reinforcement Learning: Learn through interaction with environment
    
    Key Algorithms:
    - Neural Networks: Inspired by biological neurons
    - Decision Trees: Hierarchical decision-making
    - Support Vector Machines: Geometric classification approach
    
    Applications:
    - Computer Vision: Image recognition
    - Natural Language Processing: Language understanding
    - Recommendation Systems: Personalized suggestions
    
    Challenges in ML:
    - Data Quality: Garbage in, garbage out
    - Overfitting: Model memorizes instead of generalizing
    - Computational Cost: Training large models requires resources
    - Interpretability: Black box nature of some models
    """
    
    # Save sample document
    sample_path = Path('data/documents/sample.txt')
    sample_path.parent.mkdir(parents=True, exist_ok=True)
    with open(sample_path, 'w') as f:
        f.write(sample_content)
    print(f"✓ Sample document created: {sample_path}")
    
    # Step 2: Load document
    print("\n[Step 2] Loading document...")
    loader = DocumentLoader()
    document = loader.load_document(str(sample_path))
    print(f"✓ Document loaded: {document['filename']}")
    print(f"  Content length: {len(document['content'])} characters")
    
    # Step 3: Chunk document
    print("\n[Step 3] Chunking document...")
    chunker = DocumentChunker(chunk_size=350, overlap_ratio=0.25)
    chunks = chunker.chunk_document(document, doc_id="sample_doc")
    print(f"✓ Created {len(chunks)} chunks")
    stats = chunker.get_chunk_stats()
    print(f"  Stats: avg={stats['avg_tokens']:.0f} tokens, "
          f"min={stats['min_tokens']}, max={stats['max_tokens']}")
    
    # Step 4: Initialize embedding pipeline
    print("\n[Step 4] Initializing embedding pipeline...")
    embedding_pipeline = EmbeddingPipeline(
        db_path='data/vector_store_example.json',
        device='cpu'
    )
    print("✓ Embedding pipeline initialized")
    
    # Step 5: Process chunks (embed and store)
    print("\n[Step 5] Generating embeddings and storing vectors...")
    embedding_pipeline.process_chunks(chunks)
    print(f"✓ Stored {len(chunks)} embeddings in vector store")
    
    # Step 6: Initialize retriever
    print("\n[Step 6] Initializing retriever...")
    retriever_config = RetrieverConfig(top_k=3, similarity_threshold=0.3)
    retriever = SemanticRetriever(
        embedding_pipeline=embedding_pipeline,
        config=retriever_config
    )
    print("✓ Retriever initialized")
    
    # Step 7: Initialize RAG agent
    print("\n[Step 7] Initializing RAG agent...")
    rag_agent = RAGAgent(
        retriever=retriever,
        min_similarity_score=0.3
    )
    print("✓ RAG agent initialized")
    
    # Step 8: Initialize LLM
    print("\n[Step 8] Initializing LLM...")
    llm_config = LLMConfig(
        provider="ollama",
        model="llama2",
        temperature=0.3,
        max_tokens=256
    )
    try:
        generation_pipeline = GenerationPipeline(llm_config)
        print("✓ LLM pipeline initialized")
    except Exception as e:
        print(f"⚠ LLM initialization failed: {e}")
        print("  Continuing without LLM for this example")
        generation_pipeline = None
    
    # Step 9: Test queries
    print("\n[Step 9] Testing queries with RAG pipeline...")
    
    test_queries = [
        "What are the types of machine learning?",
        "What are the challenges in machine learning?",
        "How does quantum computing work?",  # Not in document
    ]
    
    for query in test_queries:
        print(f"\n{'─'*60}")
        print(f"Query: {query}")
        print(f"{'─'*60}")
        
        # Agent processes query
        agent_response = rag_agent.process_query(query)
        
        print(f"\nAgent Decision: {agent_response['decision']}")
        print(f"Query Type: {agent_response['query_type']}")
        print(f"Reasoning: {agent_response['reasoning']}")
        
        # Show retrieved context
        if agent_response['retrieved_context']['num_results'] > 0:
            print(f"\nRetrieved {agent_response['retrieved_context']['num_results']} chunks:")
            for i, chunk in enumerate(agent_response['retrieved_context']['chunks'], 1):
                print(f"  {i}. [{chunk['chunk_id']}] Similarity: {chunk['similarity']:.3f}")
                print(f"     {chunk['content'][:80]}...")
        
        # Generate answer if appropriate
        if agent_response['should_generate'] and generation_pipeline:
            print("\n[Generating Answer...]")
            context_chunks = agent_response['retrieved_context'].get('chunks', [])
            gen_response = generation_pipeline.generate(query, context_chunks)
            
            if gen_response.get('success'):
                print(f"\nAnswer:\n{gen_response['answer']}")
                print(f"\n[Model: {gen_response['model']} | Provider: {gen_response['provider']}]")
            else:
                print(f"Generation failed: {gen_response.get('error')}")
        
        # Show decision trace
        print("\nDecision Trace:")
        print(rag_agent.explain_decision())
    
    print("\n" + "="*80)
    print("Example completed successfully!")
    print("="*80)


def example_api_usage():
    """
    Example of using the RAG system via API.
    
    Note: This requires the FastAPI server to be running:
    python api/main.py
    """
    import requests
    import json
    
    print("\n" + "="*80)
    print("RAG Agent System - API Usage Example")
    print("="*80)
    
    API_URL = "http://localhost:8000"
    
    # Check API health
    print("\n[Checking API Health...]")
    try:
        response = requests.get(f"{API_URL}/health", timeout=2)
        if response.status_code == 200:
            print("✓ API is running and healthy")
        else:
            print("✗ API returned error")
            return
    except Exception as e:
        print(f"✗ Cannot connect to API: {e}")
        print("  Make sure to run: python api/main.py")
        return
    
    # Example: Ingest document
    print("\n[Ingesting Document...]")
    sample_file = Path('data/documents/sample.txt')
    if sample_file.exists():
        try:
            with open(sample_file, 'rb') as f:
                files = {'files': (sample_file.name, f)}
                response = requests.post(f"{API_URL}/ingest", files=files)
                if response.status_code == 200:
                    result = response.json()
                    print(f"✓ {result['message']}")
                else:
                    print(f"✗ Ingestion failed: {response.json()}")
        except Exception as e:
            print(f"✗ Error: {e}")
    else:
        print(f"✗ Sample file not found: {sample_file}")
    
    # Example: Query
    print("\n[Submitting Query...]")
    query_data = {
        "query": "What are the types of machine learning?",
        "top_k": 3
    }
    
    try:
        response = requests.post(
            f"{API_URL}/query",
            json=query_data,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"Query: {result['query']}")
            print(f"\nAnswer:\n{result['answer']}")
            print(f"\nAgent Decision: {result['agent_decision']}")
            print(f"Reasoning: {result['reasoning']}")
            
            if result['sources']:
                print(f"\nSources:")
                for source in result['sources']:
                    print(f"  - {source['document']} (Similarity: {source['similarity']:.3f})")
        else:
            print(f"✗ Query failed: {response.json()}")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    print("\n" + "="*80)


if __name__ == "__main__":
    print("\nRAG Agent System - Usage Examples\n")
    
    # Run full pipeline example
    example_full_pipeline()
    
    # Uncomment below to test API (requires running server)
    # example_api_usage()
    
    print("\n✓ Examples completed!")
    print("\nNext steps:")
    print("  1. Start API: python api/main.py")
    print("  2. Start UI: streamlit run ui/app.py")
    print("  3. Upload documents via UI or API")
    print("  4. Submit queries and see RAG in action!")
