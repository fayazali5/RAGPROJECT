"""
RAG Chat Application - Streamlit UI
Features: Document upload, processing visualization, multi-source retrieval, and chat interface
"""
import os
import streamlit as st
from pathlib import Path
import plotly.graph_objects as go
import plotly.express as px
from dotenv import load_dotenv

from pdf_processor import PDFProcessor
from embeddings import EmbeddingService
from vector_store import VectorStore
from graph_store import GraphStore
from retriever import MultiRetriever

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

load_dotenv()

# Page config
st.set_page_config(
    page_title="My TextBook Assistant",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    /* Fixed header container */
    .main-header-container {
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        z-index: 999;
        background-color: white;
        padding: 0.5rem 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    /* Add padding to main content to prevent overlap with fixed header */
    .main .block-container {
        padding-top: 8rem !important;
    }
    
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        padding: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .source-badge {
        display: inline-block;
        padding: 0.25rem 0.5rem;
        border-radius: 0.25rem;
        font-size: 0.8rem;
        margin: 0.2rem;
    }
    .vector-db { background-color: #4CAF50; color: white; }
    .graph-db { background-color: #2196F3; color: white; }
    .web-search { background-color: #FF9800; color: white; }
</style>
""", unsafe_allow_html=True)


# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "documents_loaded" not in st.session_state:
    st.session_state.documents_loaded = False
if "embedding_service" not in st.session_state:
    st.session_state.embedding_service = None
if "vector_store" not in st.session_state:
    st.session_state.vector_store = None
if "graph_store" not in st.session_state:
    st.session_state.graph_store = None
if "retriever" not in st.session_state:
    st.session_state.retriever = None
if "processing_stats" not in st.session_state:
    st.session_state.processing_stats = {}


def initialize_services():
    """Initialize embedding and storage services."""
    try:
        with st.spinner("🔧 Initializing services..."):
            if st.session_state.embedding_service is None:
                st.session_state.embedding_service = EmbeddingService()
            
            if st.session_state.vector_store is None:
                st.session_state.vector_store = VectorStore()
            
            if st.session_state.graph_store is None:
                st.session_state.graph_store = GraphStore()
            
            if st.session_state.retriever is None:
                st.session_state.retriever = MultiRetriever(
                    st.session_state.embedding_service,
                    st.session_state.vector_store,
                    st.session_state.graph_store
                )
        
        return True
    except Exception as e:
        st.error(f"❌ Failed to initialize services: {str(e)}")
        return False


def process_uploaded_files(uploaded_files):
    """Process uploaded PDF files and store in both vector and graph databases."""
    if not uploaded_files:
        return
    
    # Save uploaded files temporarily
    temp_dir = Path("temp_pdfs")
    temp_dir.mkdir(exist_ok=True)
    
    for uploaded_file in uploaded_files:
        file_path = temp_dir / uploaded_file.name
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
    
    # Process PDFs
    processor = PDFProcessor()
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    try:
        # Extract and chunk
        status_text.text("📄 Extracting text from PDFs...")
        progress_bar.progress(20)
        chunks = processor.process_directory(str(temp_dir))
        
        st.session_state.processing_stats["total_chunks"] = len(chunks)
        st.session_state.processing_stats["files_processed"] = len(uploaded_files)
        
        # Generate embeddings
        status_text.text("🧮 Generating embeddings...")
        progress_bar.progress(40)
        texts = [chunk["text"] for chunk in chunks]
        embeddings = st.session_state.embedding_service.embed_texts(texts, show_progress=False)
        
        # Store in vector database
        status_text.text("💾 Storing in vector database...")
        progress_bar.progress(60)
        st.session_state.vector_store.add_documents(chunks, embeddings)
        
        # Store in graph database
        status_text.text("🕸️ Storing in graph database...")
        progress_bar.progress(80)
        st.session_state.graph_store.add_documents(chunks)
        
        progress_bar.progress(100)
        status_text.text("✅ Processing complete!")
        
        st.session_state.documents_loaded = True
        
        # Cleanup
        import shutil
        shutil.rmtree(temp_dir)
        
        st.success(f"✅ Successfully processed {len(uploaded_files)} PDF(s) into {len(chunks)} chunks!")
        
    except Exception as e:
        st.error(f"❌ Error processing files: {str(e)}")
        progress_bar.empty()
        status_text.empty()


def display_processing_stats():
    """Display processing statistics with visualizations."""
    if st.session_state.processing_stats:
        st.subheader("📊 Processing Statistics")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                "Files Processed",
                st.session_state.processing_stats.get("files_processed", 0)
            )
        
        with col2:
            st.metric(
                "Total Chunks",
                st.session_state.processing_stats.get("total_chunks", 0)
            )
        
        with col3:
            try:
                doc_count = st.session_state.vector_store.get_document_count()
                st.metric("Documents in DB", doc_count)
            except:
                st.metric("Documents in DB", "N/A")


def display_retrieval_visualization(retrieval_result, chart_key_suffix=""):
    """Visualize retrieval results with source distribution."""
    try:
        sources_used = retrieval_result.get("sources_used", [])
        confidence = retrieval_result.get("confidence", 0)
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            # Source distribution pie chart
            if sources_used:
                try:
                    source_counts = {}
                    for doc in retrieval_result.get("documents", []):
                        source_type = doc.get("source_type", "unknown")
                        source_counts[source_type] = source_counts.get(source_type, 0) + 1
                    
                    fig = go.Figure(data=[go.Pie(
                        labels=list(source_counts.keys()),
                        values=list(source_counts.values()),
                        hole=0.3
                    )])
                    fig.update_layout(
                        title="Sources Used for Retrieval",
                        height=300
                    )
                    st.plotly_chart(fig, use_container_width=True, key=f"pie_chart_{chart_key_suffix}")
                except Exception as e:
                    st.warning(f"Could not display source chart: {str(e)}")
        
        with col2:
            # Confidence gauge
            try:
                fig = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=confidence * 100,
                    title={'text': "Confidence"},
                    gauge={
                        'axis': {'range': [0, 100]},
                        'bar': {'color': "darkblue"},
                        'steps': [
                            {'range': [0, 40], 'color': "lightgray"},
                            {'range': [40, 70], 'color': "yellow"},
                            {'range': [70, 100], 'color': "lightgreen"}
                        ],
                        'threshold': {
                            'line': {'color': "red", 'width': 4},
                            'thickness': 0.75,
                            'value': 80
                        }
                    }
                ))
                fig.update_layout(height=300)
                st.plotly_chart(fig, use_container_width=True, key=f"gauge_chart_{chart_key_suffix}")
            except Exception as e:
                st.warning(f"Could not display confidence gauge: {str(e)}")
    except Exception as e:
        st.error(f"Error displaying retrieval visualization: {str(e)}")


def generate_answer(query: str, context_docs: list) -> str:
    """Generate answer using LLM with retrieved context."""
    if not OPENAI_AVAILABLE:
        return "⚠️ OpenAI not configured. Please set OPENAI_API_KEY in .env file."
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_api_key_here":
        return "⚠️ OpenAI API key not configured. Please set OPENAI_API_KEY in .env file."
    
    try:
        client = OpenAI(api_key=api_key)
        
        # Prepare context
        context = "\n\n".join([
            f"[Source: {doc.get('source_type', 'unknown')}]\n{doc.get('text', '')}"
            for doc in context_docs[:5]
        ])
        
        # Generate response
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful assistant that answers questions based on the provided context. If the context doesn't contain enough information, say so clearly."
                },
                {
                    "role": "user",
                    "content": f"Context:\n{context}\n\nQuestion: {query}\n\nAnswer based on the context above:"
                }
            ],
            temperature=0.7,
            max_tokens=500
        )
        
        return response.choices[0].message.content
    
    except Exception as e:
        return f"⚠️ Error generating answer: {str(e)}"


def main():
    """Main application."""
    
    # Auto-initialize services on first load
    if st.session_state.embedding_service is None:
        with st.spinner("🔧 Initializing services..."):
            initialize_services()
    
    # Fixed header with logo
    st.markdown('<div class="main-header-container">', unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        try:
            st.image("assets/logo.png", width=250)
        except:
            st.markdown('<div class="main-header">📚 My TextBook Assistant</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown("---")
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        st.markdown("---")
        
        # Document Upload
        st.header("👨‍🏫 Subject Expert")
        uploaded_files = st.file_uploader(
            "Upload PDF files",
            type=["pdf"],
            accept_multiple_files=True
        )
        
        if uploaded_files and st.button("📤 Process Documents"):
            if st.session_state.embedding_service is None:
                st.error("❌ Please initialize services first!")
            else:
                process_uploaded_files(uploaded_files)
        
        st.markdown("---")
        
        # Retrieval Settings
        st.header("🔍 Retrieval Settings")
        k_docs = st.slider("Number of documents to retrieve", 1, 10, 5)
        use_corrective_rag = st.checkbox("Enable Corrective RAG", value=True)
        
        st.markdown("---")
        
        # Clear Database
        if st.button("🗑️ Clear All Data", type="secondary"):
            if st.session_state.vector_store and st.session_state.graph_store:
                st.session_state.vector_store.clear_documents()
                st.session_state.graph_store.clear_documents()
                st.session_state.documents_loaded = False
                st.session_state.messages = []
                st.success("✅ All data cleared!")
    
    # Main content area
    tab1, tab2, tab3 = st.tabs(["💬 Chat", "📊 Statistics", "ℹ️ About"])
    
    with tab1:
        st.header("Ask your Subject Expert")
        
        # Check if there are existing documents in the database
        has_existing_data = False
        if st.session_state.vector_store:
            try:
                doc_count = st.session_state.vector_store.get_document_count()
                if doc_count > 0:
                    has_existing_data = True
                    if not st.session_state.documents_loaded:
                        st.success(f"✅ Found {doc_count} existing documents in the database. Chat is ready!")
                        st.session_state.documents_loaded = True
            except:
                pass
        
        if not has_existing_data and not st.session_state.documents_loaded:
            st.info("👈 Upload and process documents from the sidebar to start chatting.")
        
        # Enable chat if services are initialized (regardless of document status)
        if st.session_state.retriever:
            # Display chat messages
            for idx, message in enumerate(st.session_state.messages):
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])
                    
                    # Display sources if available
                    if "sources" in message:
                        with st.expander("📚 View Sources"):
                            for source_idx, source in enumerate(message["sources"]):
                                source_type = source.get("source_type", "unknown")
                                st.markdown(f"**Source {source_idx+1}** ({source_type})")
                                st.text(source.get("text", "")[:200] + "...")
                                st.markdown("---")
                    
                    # Display retrieval visualization if available
                    if "retrieval_result" in message:
                        with st.expander("📊 View Retrieval Details"):
                            display_retrieval_visualization(message["retrieval_result"], chart_key_suffix=f"{idx}_{message['role']}")
            
            # Chat input
            if prompt := st.chat_input("Ask a question about your documents..."):
                # Add user message
                st.session_state.messages.append({"role": "user", "content": prompt})
                with st.chat_message("user"):
                    st.markdown(prompt)
                
                # Retrieve and generate answer
                with st.chat_message("assistant"):
                    with st.spinner("🔍 Retrieving relevant information..."):
                        retrieval_result = st.session_state.retriever.retrieve_with_fallback(
                            prompt,
                            k=k_docs,
                            use_corrective_rag=use_corrective_rag
                        )
                        
                        documents = retrieval_result.get("documents", [])
                        sources_used = retrieval_result.get("sources_used", [])
                        confidence = retrieval_result.get("confidence", 0)
                        
                        # Display retrieval information before the answer
                        st.markdown("---")
                        st.markdown("### 🔍 Retrieval Information")
                        
                        # Show which sources were used
                        if sources_used:
                            source_badges = []
                            for source in sources_used:
                                if source == "vector_db":
                                    source_badges.append("🗄️ **Vector Database**")
                                elif source == "graph_db":
                                    source_badges.append("🕸️ **Graph Database**")
                                elif source == "web_search":
                                    source_badges.append("🌐 **Web Search**")
                            
                            st.markdown("**Sources Used (Fallback Chain):** " + " → ".join(source_badges))
                        
                        # Show confidence score
                        conf_color = "🟢" if confidence > 0.7 else "🟡" if confidence > 0.4 else "🔴"
                        st.markdown(f"**Confidence Score:** {conf_color} {confidence:.2%}")
                        
                        # Show number of documents retrieved
                        st.markdown(f"**Documents Retrieved:** {len(documents)} relevant chunks")
                        
                        st.markdown("---")
                        st.markdown("### 💬 Answer")
                        
                        if not documents:
                            response = "❌ I couldn't find any relevant information to answer your question."
                        else:
                            with st.spinner("💭 Generating answer..."):
                                response = generate_answer(prompt, documents)
                        
                        st.markdown(response)
                        
                        # Add assistant message with metadata
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": response,
                            "sources": documents,
                            "retrieval_result": retrieval_result
                        })
                        
                        # Show retrieval visualization
                        with st.expander("📊 View Retrieval Details", expanded=False):
                            display_retrieval_visualization(retrieval_result)
                
                # Add a "Continue Conversation" button after each answer
                if len(st.session_state.messages) > 0:
                    st.markdown("---")
                    col1, col2, col3 = st.columns([1, 2, 1])
                    with col2:
                        if st.button("💬 Continue Conversation", key="continue_chat", type="primary", use_container_width=True):
                            st.rerun()
    
    with tab2:
        st.header("Processing Statistics")
        display_processing_stats()
        
        # Database stats
        if st.session_state.vector_store and st.session_state.graph_store:
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Vector Database")
                try:
                    count = st.session_state.vector_store.get_document_count()
                    st.metric("Total Documents", count)
                except Exception as e:
                    st.error(f"Error: {str(e)}")
            
            with col2:
                st.subheader("Graph Database")
                try:
                    count = st.session_state.graph_store.get_document_count()
                    st.metric("Total Nodes", count)
                except Exception as e:
                    st.error(f"Error: {str(e)}")
    
    with tab3:
        st.header("About This Application")
        
        st.markdown("""
        ## 🤖 Advanced RAG System
        
        This application implements a sophisticated Retrieval-Augmented Generation (RAG) system with:
        
        ### ✨ Features
        
        1. **Multi-Source Storage**
           - 🗄️ PostgreSQL Vector Database (Neon DB with pgvector)
           - 🕸️ Neo4j Graph Database
        
        2. **Smart Retrieval**
           - 📊 Vector similarity search
           - 🔗 Graph-based contextual retrieval
           - 🌐 Web search fallback (Tavily)
        
        3. **Corrective RAG (CRAG)**
           - ✅ Context validation
           - 🔄 Automatic fallback mechanisms
           - 📈 Confidence scoring
        
        4. **Embeddings**
           - 🤗 HuggingFace all-MiniLM-L6-v2
           - ⚡ Fast and accurate semantic search
        
        ### 🚀 Getting Started
        
        1. Click "Initialize Services" in the sidebar
        2. Upload your PDF documents
        3. Process the documents
        4. Start asking questions!
        
        ### 🔧 Configuration
        
        Configure the following in your `.env` file:
        - PostgreSQL/Neon credentials
        - Neo4j connection (Docker)
        - OpenAI API key (for answer generation)
        - Tavily API key (for web search)
        """)


if __name__ == "__main__":
    main()
