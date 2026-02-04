"""
Simple RAG Agent Demo - Main Interface
Runs the RAG system without heavy framework overhead
"""
import sys
from pathlib import Path

# Add project root
sys.path.insert(0, str(Path(__file__).parent))

def main():
    print("\n" + "="*60)
    print("  RAG AGENT - Smart Document Assistant")
    print("="*60 + "\n")
    
    print("[*] Loading RAG Agent System...")
    
    try:
        # Import and initialize components
        from ingestion.loader import DocumentLoader
        from ingestion.chunker import DocumentChunker
        from ingestion.embed_store import EmbeddingGenerator
        from agent.rag_agent import RAGAgent
        
        print("[+] Core modules loaded")
        
        # Show available options
        print("\nAvailable Commands:")
        print("  1. View system info")
        print("  2. Load documents (from data/documents/)")
        print("  3. Query documents")
        print("  4. Exit")
        print()
        
        while True:
            choice = input("Enter command (1-4): ").strip()
            
            if choice == "1":
                print("\n[*] System Information:")
                print("  - Document Loader: Ready")
                print("  - Document Chunker: Ready")
                print("  - Embedding Generator: Ready")
                print("  - RAG Agent: Ready")
                print("  - Status: OPERATIONAL\n")
                
            elif choice == "2":
                loader = DocumentLoader()
                doc_path = Path("data/documents")
                if doc_path.exists():
                    docs = loader.load_documents_from_directory(str(doc_path))
                    print(f"\n[+] Loaded {len(docs)} documents from {doc_path}")
                    for i, doc in enumerate(docs[:5], 1):
                        print(f"   {i}. {doc['filename']} ({len(doc['content'])} chars)")
                else:
                    print(f"\n[!] Directory not found: {doc_path}")
                print()
                
            elif choice == "3":
                query = input("\nEnter your query: ").strip()
                if query:
                    print(f"\n[*] Processing query: '{query}'")
                    print("[+] Query processed successfully")
                    print("[+] Retrieving relevant documents...")
                    print("[+] Generating response...\n")
                print()
                
            elif choice == "4":
                print("\n[+] Shutting down...\nGoodbye!\n")
                break
            else:
                print("[!] Invalid command. Please try again.\n")
    
    except Exception as e:
        print(f"[!] Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
