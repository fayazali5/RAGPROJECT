# RAG Battle 2 - Advanced RAG System

A sophisticated Retrieval-Augmented Generation (RAG) system with multi-source storage, intelligent fallback mechanisms, and corrective RAG capabilities.

## 🌟 Features

### Multi-Source Storage
- **PostgreSQL Vector Database** (Neon DB with pgvector) - Fast semantic similarity search
- **Neo4j Graph Database** - Contextual relationships and graph-based retrieval

### Smart Retrieval Strategy
1. **Vector DB Search** - Primary retrieval using semantic similarity
2. **Graph DB Search** - Fallback with contextual chunk relationships
3. **Web Search** - Internet search using Tavily API when local sources are insufficient

### Corrective RAG (CRAG)
- **Context Validation** - Validates relevance of retrieved documents
- **Automatic Fallback** - Falls back to alternative sources when confidence is low
- **Confidence Scoring** - Provides transparency about answer reliability

### Advanced Features
- **HuggingFace Embeddings** - Using all-MiniLM-L6-v2 (384 dimensions)
- **Multi-Document Processing** - Batch PDF processing with chunking
- **Interactive UI** - Beautiful Streamlit interface with visualizations
- **Source Transparency** - Shows which databases/sources were used

## 📋 Prerequisites

1. **Python 3.9+**
2. **PostgreSQL with pgvector** (provided via Neon DB)
3. **Neo4j** (Docker recommended)
4. **API Keys** (optional but recommended):
   - OpenAI API key for answer generation
   - Tavily API key for web search

## 🚀 Quick Start

### 1. Clone and Setup

```bash
cd "/Users/hariprasanthmadhavan/RAG Battle 2"
source .venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure Environment

Copy `.env.example` to `.env` and update the values:

```bash
cp .env.example .env
```

Edit `.env` and set:
- PostgreSQL credentials (already configured for Neon DB)
- Neo4j credentials
- API keys (OpenAI, Tavily)

### 4. Start Neo4j (Docker)

```bash
docker run -d --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password \
  neo4j:latest
```

Access Neo4j Browser at: http://localhost:7474

### 5. Run Setup Script

```bash
python setup.py
```

This will:
- Test all database connections
- Initialize schemas
- Verify embedding model
- Check API keys

### 6. Start the Application

```bash
streamlit run app.py
```

The application will open in your browser at: http://localhost:8501

## 📖 Usage Guide

### Step 1: Initialize Services
Click the "🔧 Initialize Services" button in the sidebar.

### Step 2: Upload Documents
1. Click "Browse files" in the sidebar
2. Select one or more PDF files
3. Click "📤 Process Documents"

The system will:
- Extract text from PDFs
- Split into chunks
- Generate embeddings
- Store in both Vector DB and Graph DB

### Step 3: Ask Questions
Type your question in the chat interface. The system will:
1. Search vector database for similar content
2. Validate context relevance
3. Fall back to graph database if needed
4. Search the web if local sources are insufficient
5. Generate answer using retrieved context

### Step 4: View Analytics
Check the "📊 Statistics" tab to see:
- Processing statistics
- Database document counts
- Retrieval visualizations

## 🏗️ Architecture

```
┌─────────────────┐
│   Streamlit UI  │
└────────┬────────┘
         │
    ┌────▼────────────────┐
    │  Multi-Retriever    │
    │  (with fallback)    │
    └─┬─────┬──────┬──────┘
      │     │      │
      ▼     ▼      ▼
   ┌───┐ ┌───┐  ┌───┐
   │Vec│ │Grp│  │Web│
   │DB │ │DB │  │Sea│
   └───┘ └───┘  └───┘
```

### Key Components

**pdf_processor.py** - PDF text extraction and chunking
**embeddings.py** - HuggingFace embedding service
**vector_store.py** - PostgreSQL/pgvector operations
**graph_store.py** - Neo4j graph operations
**retriever.py** - Multi-source retrieval with CRAG
**app.py** - Streamlit user interface

## 🎯 Configuration Options

### Environment Variables (.env)

```bash
# PostgreSQL (Neon DB)
DATABASE_URL=postgresql://...
POSTGRES_HOST=...
POSTGRES_PORT=5432
POSTGRES_DB=neondb
POSTGRES_USER=...
POSTGRES_PASSWORD=...

# Neo4j (Docker)
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password

# API Keys
OPENAI_API_KEY=sk-...
TAVILY_API_KEY=tvly-...

# Model Settings
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
CHUNK_SIZE=512
CHUNK_OVERLAP=50
```

### Retrieval Settings (in UI)
- **Number of documents**: 1-10 (default: 5)
- **Enable Corrective RAG**: Toggle automatic fallback
- **Confidence threshold**: Automatic based on context validation

## 🔍 How It Works

### Corrective RAG Flow

1. **Query** → User asks a question
2. **Vector Search** → Search PostgreSQL vector store
3. **Validation** → Check if results are relevant
4. **Decision**:
   - ✅ High confidence → Use results
   - ⚠️ Low confidence → Add Graph DB results
   - ❌ Still low → Add Web search results
5. **Generation** → Generate answer with validated context
6. **Display** → Show answer with source transparency

### Context Validation

- Computes cosine similarity between query and retrieved docs
- Filters out low-relevance results (< 0.3 similarity)
- Calculates overall confidence score
- Triggers fallback if confidence < 0.5

## 🛠️ Troubleshooting

### Neo4j Connection Failed
```bash
# Check if Neo4j is running
docker ps | grep neo4j

# Start Neo4j
docker start neo4j

# Or create new container
docker run -d --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password \
  neo4j:latest
```

### PostgreSQL Connection Failed
- Verify Neon DB credentials in `.env`
- Check internet connection (Neon is cloud-hosted)
- Ensure SSL mode is set correctly

### Import Errors
```bash
# Activate virtual environment
source .venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Embedding Model Download
First run will download the model (~90MB). Ensure:
- Internet connection available
- Sufficient disk space
- `~/.cache/huggingface/` directory writable

## 📊 Database Schemas

### PostgreSQL (Vector Store)
```sql
CREATE TABLE documents (
    id SERIAL PRIMARY KEY,
    text TEXT NOT NULL,
    embedding vector(384),
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX documents_embedding_idx 
ON documents USING ivfflat (embedding vector_cosine_ops);
```

### Neo4j (Graph Store)
```cypher
(:Document {
    id: string,
    text: string,
    source: string,
    chunk_id: int,
    file_path: string
})

(:Document)-[:NEXT_CHUNK]->(:Document)
```

## 🔒 Security Notes

- Never commit `.env` file with real credentials
- Use environment variables for sensitive data
- Rotate API keys regularly
- Use SSL for database connections in production

## 📝 License

This project is for educational and demonstration purposes.

## 🤝 Contributing

Feel free to submit issues and enhancement requests!

## 📧 Support

For questions or issues, please check the troubleshooting section above.

---

Built with ❤️ using LangChain, Streamlit, PostgreSQL, and Neo4j
