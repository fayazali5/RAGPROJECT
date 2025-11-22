# Project Structure

```
RAG Battle 2/
├── .env                      # Environment configuration (PostgreSQL, Neo4j, API keys)
├── .env.example              # Template for environment variables
├── .gitignore                # Git ignore rules
├── .venv/                    # Python virtual environment
├── requirements.txt          # Python dependencies
├── docker-compose.yml        # Neo4j Docker configuration
│
├── README.md                 # Main project documentation
├── USAGE_GUIDE.md           # Comprehensive usage instructions
│
├── quickstart.sh            # Quick setup script
├── start_neo4j.sh           # Neo4j startup helper
├── setup.py                 # Setup verification script
│
├── pdf_processor.py         # PDF extraction and chunking
├── embeddings.py            # HuggingFace embedding service
├── vector_store.py          # PostgreSQL/pgvector operations
├── graph_store.py           # Neo4j graph database operations
├── retriever.py             # Multi-source retrieval with CRAG
├── app.py                   # Streamlit UI application
│
└── sample_pdfs/             # Directory for PDF documents
    └── README.md            # Instructions for PDF placement
```

## Core Modules

### 1. pdf_processor.py
- Extracts text from PDF files using pypdf
- Chunks text with RecursiveCharacterTextSplitter
- Configurable chunk size (512) and overlap (50)
- Preserves metadata (filename, page numbers, etc.)

### 2. embeddings.py
- Uses HuggingFace sentence-transformers
- Model: all-MiniLM-L6-v2 (384 dimensions)
- Batch processing for efficiency
- Cosine similarity calculation

### 3. vector_store.py
- PostgreSQL with pgvector extension (Neon DB)
- Stores document embeddings as vectors
- IVFFlat index for fast similarity search
- Supports threshold-based filtering

### 4. graph_store.py
- Neo4j graph database
- Creates document nodes with relationships
- NEXT_CHUNK relationships for context
- Full-text search capabilities
- Context window retrieval

### 5. retriever.py
- Multi-source retrieval strategy
- Context validation with relevance scoring
- Automatic fallback mechanism:
  1. Vector DB (primary)
  2. Graph DB (secondary)
  3. Web Search (tertiary - via Tavily)
- Corrective RAG (CRAG) implementation
- Deduplication and ranking

### 6. app.py
- Streamlit web interface
- Document upload and processing
- Interactive chat interface
- Visualization components:
  - Source distribution charts
  - Confidence gauges
  - Processing statistics
- Session state management

## Data Flow

```
PDF Upload
    ↓
Text Extraction (pdf_processor.py)
    ↓
Chunking (512 tokens, 50 overlap)
    ↓
Embedding Generation (embeddings.py)
    ↓
    ├──→ Vector Store (vector_store.py)
    │    └── PostgreSQL + pgvector
    │
    └──→ Graph Store (graph_store.py)
         └── Neo4j with relationships

Query
    ↓
Embedding Generation
    ↓
Multi-Retriever (retriever.py)
    ↓
    ├──→ Vector DB Search
    │    └── Cosine similarity
    │
    ├──→ Context Validation
    │    └── Relevance scoring
    │
    ├──→ Graph DB Search (if needed)
    │    └── Full-text + relationships
    │
    └──→ Web Search (if needed)
         └── Tavily API

    ↓
Deduplication & Ranking
    ↓
Answer Generation (OpenAI GPT)
    ↓
Display with Sources & Confidence
```

## Configuration

### Environment Variables (.env)

```bash
# PostgreSQL (Neon DB)
DATABASE_URL=postgresql://...
POSTGRES_HOST=...
POSTGRES_PORT=5432
POSTGRES_DB=neondb
POSTGRES_USER=...
POSTGRES_PASSWORD=...

# Neo4j (Local Docker)
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password

# API Keys (Optional)
OPENAI_API_KEY=sk-...
TAVILY_API_KEY=tvly-...

# Model Settings
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
CHUNK_SIZE=512
CHUNK_OVERLAP=50
```

### Database Schemas

#### PostgreSQL (Vector Store)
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

#### Neo4j (Graph Store)
```cypher
(:Document {
    id: string,
    text: string,
    source: string,
    chunk_id: int,
    file_path: string
})

(:Document)-[:NEXT_CHUNK]->(:Document)

// Indexes
CREATE CONSTRAINT document_id FOR (d:Document) REQUIRE d.id IS UNIQUE;
CREATE INDEX chunk_id_index FOR (d:Document) ON (d.chunk_id);
CREATE FULLTEXT INDEX document_text FOR (d:Document) ON EACH [d.text];
```

## Key Features Implementation

### 1. Multi-Source Storage
- **Vector DB**: Fast semantic search using pgvector
- **Graph DB**: Contextual relationships via Neo4j
- Both populated simultaneously during document processing

### 2. Corrective RAG (CRAG)
```python
# Implemented in retriever.py
1. Retrieve from Vector DB
2. Validate context relevance
3. If confidence < threshold:
   - Retrieve from Graph DB
   - Add to results
4. If still low confidence:
   - Retrieve from Web
   - Add to results
5. Deduplicate and rank
6. Return top-k results
```

### 3. Context Validation
```python
# Relevance scoring
- Compute cosine similarity between query and documents
- Filter out results < 0.3 similarity
- Calculate confidence from top-3 scores
- Trigger fallback if confidence < 0.5
```

### 4. Fallback Mechanism
```
Priority Order:
1. Vector Database (PostgreSQL)
   - Fastest, most accurate for semantic search
   
2. Graph Database (Neo4j)
   - Better for contextual/relationship queries
   - Provides surrounding chunks
   
3. Web Search (Tavily)
   - External knowledge
   - Current information
```

## Dependencies

### Core Libraries
- **langchain**: LLM orchestration
- **sentence-transformers**: Embeddings (all-MiniLM-L6-v2)
- **psycopg2-binary**: PostgreSQL driver
- **pgvector**: Vector extension
- **neo4j**: Graph database driver
- **streamlit**: Web UI
- **pypdf**: PDF processing

### Optional
- **openai**: GPT answer generation
- **tavily-python**: Web search
- **plotly**: Visualizations

## Performance Considerations

### Embedding Generation
- Batch size: 32 documents
- First run: ~30s (model download)
- Subsequent: ~1-2s per batch

### Vector Search
- IVFFlat index for speed
- Typical query: <100ms
- Scales to millions of documents

### Graph Search
- Full-text index on document text
- Context window retrieval
- Typical query: <200ms

## Security Notes

### Sensitive Data
- Never commit `.env` file
- Use environment variables for credentials
- Rotate API keys regularly

### Database Security
- PostgreSQL: SSL required (Neon)
- Neo4j: Change default password
- Use strong authentication

## Maintenance

### Regular Tasks
- Clear old/irrelevant documents
- Monitor database sizes
- Update dependencies: `pip install -r requirements.txt --upgrade`
- Backup important data

### Neo4j Maintenance
```bash
# Check status
docker-compose ps

# View logs
docker-compose logs -f neo4j

# Backup data
docker-compose exec neo4j neo4j-admin dump --to=/tmp/backup.dump

# Restore
docker-compose exec neo4j neo4j-admin load --from=/tmp/backup.dump
```

## Testing

### Unit Tests
```bash
# Test individual modules
python pdf_processor.py
python embeddings.py
python vector_store.py
python graph_store.py
```

### Integration Test
```bash
# Full setup verification
python setup.py
```

### Manual Testing
1. Upload test PDF
2. Process document
3. Ask test questions
4. Verify sources used
5. Check confidence scores

## Troubleshooting

See USAGE_GUIDE.md for comprehensive troubleshooting steps.

## Future Enhancements

### Potential Improvements
- [ ] Support for more file formats (DOCX, TXT, HTML)
- [ ] Advanced filtering (by date, source, etc.)
- [ ] Conversation history persistence
- [ ] User authentication
- [ ] Custom LLM integration
- [ ] Batch document upload
- [ ] Export functionality
- [ ] Analytics dashboard
- [ ] API endpoints

### Optimization
- [ ] Caching layer for frequent queries
- [ ] Parallel embedding generation
- [ ] Query result caching
- [ ] Incremental indexing

---

**Version**: 1.0.0  
**Last Updated**: November 22, 2025  
**Python Version**: 3.13+  
**Status**: Production Ready ✅
