# 🚀 Quick Start Guide - RAG Battle 2

## ✅ Current Status

Your RAG system is **fully configured and ready to use**!

### ✓ What's Already Set Up

1. **Virtual Environment** - Python dependencies installed
2. **PostgreSQL (Neon DB)** - Vector database connected and initialized
3. **Neo4j** - Graph database running in Docker
4. **Embedding Model** - HuggingFace all-MiniLM-L6-v2 downloaded (384-dim)
5. **All Python packages** - Installed and verified

---

## 🎯 How to Run the Application

### Method 1: Quick Start (Recommended)

```bash
cd "/Users/hariprasanthmadhavan/RAG Battle 2"
source .venv/bin/activate
streamlit run app.py
```

The app will automatically open in your browser at: **http://localhost:8501**

### Method 2: Using the Script

```bash
cd "/Users/hariprasanthmadhavan/RAG Battle 2"
./quickstart.sh
streamlit run app.py
```

---

## 📖 Step-by-Step Usage

### Step 1: Start the Application

```bash
cd "/Users/hariprasanthmadhavan/RAG Battle 2"
source .venv/bin/activate
streamlit run app.py
```

### Step 2: Initialize Services

In the Streamlit UI:
1. Click **"🔧 Initialize Services"** button in the left sidebar
2. Wait for confirmation message: "✅ Services initialized!"

### Step 3: Upload PDF Documents

1. Click **"Browse files"** in the sidebar
2. Select one or more PDF files from your computer
3. Click **"📤 Process Documents"**
4. Watch the progress bar as the system:
   - Extracts text from PDFs
   - Generates embeddings (384-dim vectors)
   - Stores in PostgreSQL vector database
   - Stores in Neo4j graph database

### Step 4: Ask Questions

1. Type your question in the chat input box at the bottom
2. Press Enter or click Send
3. The system will:
   - Search vector database first
   - Fall back to graph database if needed
   - Search the web if local results are insufficient (requires Tavily API key)
   - Display answer with source transparency

### Step 5: View Results

- **Chat Interface**: See answers with confidence scores
- **Source Information**: Expand to see which documents were used
- **Retrieval Details**: View pie chart showing which databases/sources contributed
- **Statistics Tab**: Check processing stats and database counts

---

## 🔧 Configuration

### Environment Variables (.env)

Your `.env` file is already configured with:

```bash
# PostgreSQL (Neon DB) - ✅ CONFIGURED
DATABASE_URL=postgresql://neondb_owner:npg_...
POSTGRES_HOST=ep-billowing-queen-ahfxzvi1-pooler...
POSTGRES_PORT=5432

# Neo4j (Docker) - ✅ RUNNING
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password

# Optional API Keys (for enhanced features)
OPENAI_API_KEY=your_openai_api_key_here  # For answer generation
TAVILY_API_KEY=your_tavily_api_key_here  # For web search
```

### To Add API Keys (Optional but Recommended)

Edit `.env` file:

```bash
# For GPT-powered answer generation
OPENAI_API_KEY=sk-your-actual-key-here

# For web search fallback
TAVILY_API_KEY=tvly-your-actual-key-here
```

---

## 🎨 Features Overview

### 1. Multi-Source Storage
- **PostgreSQL Vector DB**: Fast semantic similarity search using pgvector
- **Neo4j Graph DB**: Contextual relationships between document chunks

### 2. Smart Retrieval with Fallback
```
Query → Vector DB → Graph DB → Web Search
         (1st)      (2nd)        (3rd)
```

### 3. Context Validation
- Cosine similarity scoring
- Relevance threshold filtering (>0.3)
- Confidence calculation

### 4. Corrective RAG (CRAG)
- Automatically detects low-quality results
- Triggers fallback to alternative sources
- Combines results from multiple sources

### 5. Beautiful Visualizations
- Source distribution pie charts
- Confidence gauges
- Processing statistics
- Database metrics

---

## 📊 Understanding the UI

### Sidebar
- **Configuration**: Initialize services
- **Document Management**: Upload and process PDFs
- **Retrieval Settings**: Adjust parameters
- **Clear Data**: Reset all databases

### Main Tabs

**💬 Chat Tab**
- Main interface for asking questions
- View answers with sources
- Expandable retrieval details

**📊 Statistics Tab**
- Files processed count
- Total chunks created
- Documents in databases

**ℹ️ About Tab**
- Feature documentation
- Getting started guide
- Configuration help

---

## 🛠️ Managing Neo4j

### Check Status
```bash
docker-compose ps
```

### View Logs
```bash
docker-compose logs -f neo4j
```

### Stop Neo4j
```bash
docker-compose down
```

### Restart Neo4j
```bash
docker-compose restart neo4j
```

### Access Neo4j Browser
Open: **http://localhost:7474**
- Username: `neo4j`
- Password: `password`

### Useful Cypher Queries

```cypher
// Count all documents
MATCH (d:Document) RETURN count(d)

// View sample documents
MATCH (d:Document) RETURN d LIMIT 10

// Find documents with relationships
MATCH (d1:Document)-[:NEXT_CHUNK]->(d2:Document) 
RETURN d1, d2 LIMIT 5

// Clear all data
MATCH (d:Document) DETACH DELETE d
```

---

## 📝 Example Workflows

### Basic Question-Answering

1. Upload a PDF about "Machine Learning"
2. Wait for processing to complete
3. Ask: "What is supervised learning?"
4. View answer with source documents

### Multi-Document Synthesis

1. Upload multiple PDFs on related topics
2. Ask: "Compare the approaches mentioned in these documents"
3. System combines information from multiple sources

### Using Web Fallback

1. Ask a question not covered in your documents
2. System will automatically search the web (if Tavily configured)
3. See results from both local and web sources

---

## 🚨 Troubleshooting

### App Won't Start

```bash
# Ensure virtual environment is activated
source .venv/bin/activate

# Check if all packages are installed
pip list | grep -E "(streamlit|langchain|neo4j)"

# Reinstall if needed
pip install -r requirements.txt
```

### Neo4j Connection Failed

```bash
# Check if Neo4j is running
docker ps | grep neo4j

# Start if not running
docker-compose up -d

# Wait 30 seconds for startup
sleep 30
```

### PostgreSQL Connection Issues

- Check internet connection (Neon DB is cloud-hosted)
- Verify credentials in `.env` file
- Test connection: `python setup.py`

### Embedding Model Issues

```bash
# Clear cache and redownload
rm -rf ~/.cache/huggingface/hub

# Run setup again
python setup.py
```

### "No PDF files found" Error

- Ensure PDFs are in a valid format
- Check file permissions
- Try with different PDF files

---

## 💡 Tips & Best Practices

### Document Processing
- **Optimal chunk size**: 512 tokens (default)
- **Overlap**: 50 tokens for context preservation
- **File naming**: Use descriptive names (becomes metadata)

### Query Writing
- Be specific in your questions
- Use keywords from your documents
- Ask follow-up questions for clarification

### Performance
- First query may be slower (model initialization)
- Subsequent queries are much faster
- Larger documents take longer to process

### Database Management
- Periodically clear old/irrelevant documents
- Monitor database sizes
- Use descriptive source names

---

## 📚 Advanced Features

### Adjusting Retrieval Parameters

In the sidebar:
- **K Documents**: Number of results (1-10)
- **Corrective RAG**: Enable/disable fallback

### Custom Chunking

Edit `pdf_processor.py`:
```python
self.chunk_size = 1024  # Larger chunks
self.chunk_overlap = 100  # More overlap
```

### Similarity Threshold

Edit `retriever.py`:
```python
self.relevance_threshold = 0.5  # Higher = stricter
```

---

## 🔄 Regular Maintenance

### Daily
- Check Neo4j container status
- Monitor storage usage

### Weekly
- Review and clean duplicate documents
- Update API keys if needed

### Monthly
- Update Python packages
- Backup important documents
- Check for Neo4j updates

---

## 📞 Getting Help

### Check Logs
```bash
# Streamlit logs (in terminal)
# Neo4j logs
docker-compose logs neo4j

# Python errors
python setup.py
```

### Test Components
```bash
# Test all connections
python setup.py

# Test individual modules
python pdf_processor.py
python embeddings.py
python vector_store.py
python graph_store.py
```

---

## 🎉 You're Ready!

Everything is configured and working. Just run:

```bash
streamlit run app.py
```

And start chatting with your documents!

---

**Built with ❤️ using:**
- 🐍 Python 3.13
- 🤗 HuggingFace Transformers
- 🗄️ PostgreSQL + pgvector (Neon DB)
- 🕸️ Neo4j Graph Database
- 🎨 Streamlit
- 🦜 LangChain
