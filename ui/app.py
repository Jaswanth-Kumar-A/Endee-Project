"""
Streamlit User Interface

Provides a simple web-based UI for the RAG Agent system.
Allows users to upload documents and query the system interactively.

Features:
    - Document upload interface
    - Query input and response display
    - Source attribution visualization
    - Agent decision transparency
    - System statistics

Author: Jaswanth
"""

import streamlit as st
import requests
import json
from typing import Dict, Any, List
from pathlib import Path


# Configuration
API_URL = "http://localhost:8000"
PAGE_TITLE = "RAG Agent–Based Smart Document Assistant"


# Page configuration
st.set_page_config(
    page_title=PAGE_TITLE,
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom styling
st.markdown("""
    <style>
    .main {
        padding: 2rem;
    }
    .stTabs [data-baseweb="tab-list"] button {
        font-size: 1.1rem;
        font-weight: bold;
    }
    .source-box {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .answer-box {
        background-color: #e8f5e9;
        padding: 1.5rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
        border-left: 4px solid #4caf50;
    }
    .error-box {
        background-color: #ffebee;
        padding: 1.5rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
        border-left: 4px solid #f44336;
    }
    </style>
""", unsafe_allow_html=True)


def check_api_health() -> bool:
    """Check if API is running."""
    try:
        response = requests.get(f"{API_URL}/health", timeout=2)
        return response.status_code == 200
    except:
        return False


def upload_documents(files) -> Dict[str, Any]:
    """Upload documents to the system."""
    if not files:
        return {'status': 'error', 'message': 'No files selected'}
    
    try:
        # Prepare files for upload
        file_data = []
        for file in files:
            file_data.append(('files', (file.name, file, 'application/octet-stream')))
        
        # Upload to API
        response = requests.post(
            f"{API_URL}/ingest",
            files=file_data,
            timeout=60
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            error_detail = response.json().get('detail', 'Unknown error')
            return {'status': 'error', 'message': error_detail}
            
    except Exception as e:
        return {'status': 'error', 'message': f'Upload failed: {str(e)}'}


def query_system(query: str, top_k: int = 5) -> Dict[str, Any]:
    """Send query to RAG system."""
    try:
        response = requests.post(
            f"{API_URL}/query",
            json={'query': query, 'top_k': top_k},
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            error_detail = response.json().get('detail', 'Unknown error')
            return {'status': 'error', 'message': error_detail}
            
    except Exception as e:
        return {'status': 'error', 'message': f'Query failed: {str(e)}'}


def get_system_stats() -> Dict[str, Any]:
    """Get system statistics."""
    try:
        response = requests.get(f"{API_URL}/stats", timeout=5)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return {}


def get_last_trace() -> Dict[str, Any]:
    """Get last query trace."""
    try:
        response = requests.get(f"{API_URL}/trace", timeout=5)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return {}


# Main app
st.title("🤖 " + PAGE_TITLE)
st.markdown("---")

# Sidebar
with st.sidebar:
    st.header("System Status")
    
    api_healthy = check_api_health()
    if api_healthy:
        st.success("✓ API Connected")
        stats = get_system_stats()
        if stats:
            st.metric("Documents Loaded", stats.get('documents_loaded', 0))
            st.metric(
                "Vectors Stored",
                stats.get('vector_store_stats', {}).get('total_vectors', 0)
            )
    else:
        st.error("✗ API Not Connected")
        st.warning("Make sure the API is running: `python api/main.py`")
    
    st.markdown("---")
    st.header("Settings")
    
    top_k = st.slider(
        "Top-K Results",
        min_value=1,
        max_value=10,
        value=5,
        help="Number of document chunks to retrieve"
    )
    
    st.markdown("---")
    st.header("About")
    st.info(
        """
        **RAG Agent System**
        
        - Vector Database: Endee
        - Embeddings: Sentence-Transformers
        - LLM: Ollama / OpenAI
        - Agent: Rule-based RAG Agent
        
        [GitHub](https://github.com/EndeeLabs/endee)
        """
    )


# Tabs
tab1, tab2, tab3 = st.tabs(["📤 Ingest", "💬 Query", "🔍 Debug"])


# Tab 1: Document Ingestion
with tab1:
    st.header("Upload Documents")
    st.write("Upload PDF or TXT documents to build the knowledge base.")
    
    uploaded_files = st.file_uploader(
        "Choose files",
        type=["pdf", "txt"],
        accept_multiple_files=True,
        help="Select one or more PDF or TXT files"
    )
    
    if st.button("📤 Upload and Process", type="primary"):
        if uploaded_files:
            with st.spinner("Processing documents..."):
                result = upload_documents(uploaded_files)
                
                if result.get('status') == 'success' or 'documents_ingested' in result:
                    st.success(f"✓ {result.get('message', 'Documents processed successfully!')}")
                    st.info(
                        f"📊 Ingested: {result.get('documents_ingested', 0)} documents "
                        f"with {result.get('total_chunks', 0)} chunks"
                    )
                else:
                    st.error(f"✗ {result.get('message', 'Upload failed')}")
        else:
            st.warning("Please select files to upload")


# Tab 2: Query Interface
with tab2:
    st.header("Ask a Question")
    st.write("Query your documents with natural language questions.")
    
    user_query = st.text_area(
        "Enter your question:",
        placeholder="What information can you find in the documents?",
        height=100,
        help="Ask questions about your uploaded documents"
    )
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        if st.button("❓ Submit Query", type="primary", use_container_width=True):
            if user_query.strip():
                with st.spinner("Processing query..."):
                    result = query_system(user_query, top_k=top_k)
                    
                    if 'answer' in result:
                        st.markdown("### Answer")
                        st.markdown(f'<div class="answer-box">{result["answer"]}</div>', 
                                  unsafe_allow_html=True)
                        
                        # Agent Decision
                        st.markdown("### Agent Decision")
                        decision = result.get('agent_decision', 'Unknown')
                        st.info(f"**Decision**: {decision}")
                        st.write(f"**Reasoning**: {result.get('reasoning', 'N/A')}")
                        
                        # Sources
                        sources = result.get('sources', [])
                        if sources:
                            st.markdown("### 📚 Sources")
                            for source in sources:
                                with st.container():
                                    st.markdown(
                                        f'<div class="source-box">'
                                        f'<b>📄 {source["document"]}</b><br>'
                                        f'Chunk: {source["chunk_id"]}<br>'
                                        f'Similarity: {source.get("similarity", 0):.3f}'
                                        f'</div>',
                                        unsafe_allow_html=True
                                    )
                        else:
                            st.info("No sources referenced")
                    else:
                        st.error(f"✗ {result.get('message', 'Query failed')}")
            else:
                st.warning("Please enter a question")
    
    with col2:
        if st.button("🗑️ Clear", use_container_width=True):
            st.rerun()


# Tab 3: Debug Information
with tab3:
    st.header("System Debug Information")
    
    # System Statistics
    st.subheader("📊 System Statistics")
    stats = get_system_stats()
    if stats:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Documents", stats.get('documents_loaded', 0))
        with col2:
            st.metric("Total Vectors", stats.get('vector_store_stats', {}).get('total_vectors', 0))
        with col3:
            st.metric("Embedding Dim", stats.get('embedding_dimension', 384))
    
    st.markdown("---")
    
    # Last Query Trace
    st.subheader("🔍 Last Query Trace")
    trace = get_last_trace()
    if trace.get('last_trace', {}).get('steps'):
        st.write("**Decision Trace:**")
        for i, step in enumerate(trace['last_trace']['steps'], 1):
            st.write(f"{i}. {step}")
        
        st.markdown("---")
        st.write("**Agent Explanation:**")
        st.code(trace.get('explanation', 'No explanation available'))
    else:
        st.info("No query trace available yet. Submit a query to see the trace.")
    
    st.markdown("---")
    
    # API Health
    st.subheader("🏥 API Health")
    if check_api_health():
        st.success("API is running and responding")
    else:
        st.error("API is not responding. Check if it's running on port 8000")


# Footer
st.markdown("---")
st.markdown("""
    <div style='text-align: center; color: gray; font-size: 0.9rem;'>
    RAG Agent–Based Smart Document Assistant v1.0 | 
    Powered by Endee, Sentence-Transformers, and Ollama
    </div>
""", unsafe_allow_html=True)
