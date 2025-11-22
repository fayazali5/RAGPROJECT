"""
Setup script to initialize databases and verify connections.
Run this before starting the application.
"""
import os
import sys
from dotenv import load_dotenv

load_dotenv()


def test_postgresql():
    """Test PostgreSQL connection."""
    print("\n📊 Testing PostgreSQL (Neon DB) connection...")
    try:
        import psycopg2
        database_url = os.getenv("DATABASE_URL")
        
        conn = psycopg2.connect(database_url)
        cursor = conn.cursor()
        cursor.execute("SELECT version();")
        version = cursor.fetchone()
        cursor.close()
        conn.close()
        
        print(f"✅ PostgreSQL connected: {version[0][:50]}...")
        return True
    except Exception as e:
        print(f"❌ PostgreSQL connection failed: {str(e)}")
        return False


def test_neo4j():
    """Test Neo4j connection."""
    print("\n🕸️  Testing Neo4j connection...")
    try:
        from neo4j import GraphDatabase
        
        uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        user = os.getenv("NEO4J_USER", "neo4j")
        password = os.getenv("NEO4J_PASSWORD", "password")
        
        driver = GraphDatabase.driver(uri, auth=(user, password))
        with driver.session() as session:
            result = session.run("RETURN 1 as test")
            test = result.single()["test"]
        driver.close()
        
        print(f"✅ Neo4j connected successfully")
        return True
    except Exception as e:
        print(f"❌ Neo4j connection failed: {str(e)}")
        print("💡 Make sure Neo4j is running in Docker:")
        print("   docker run -d --name neo4j \\")
        print("     -p 7474:7474 -p 7687:7687 \\")
        print("     -e NEO4J_AUTH=neo4j/password \\")
        print("     neo4j:latest")
        return False


def test_embedding_model():
    """Test embedding model loading."""
    print("\n🤗 Testing HuggingFace embedding model...")
    try:
        from sentence_transformers import SentenceTransformer
        
        model_name = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
        model = SentenceTransformer(model_name)
        
        # Test embedding
        test_text = "This is a test sentence."
        embedding = model.encode(test_text)
        
        print(f"✅ Embedding model loaded: {model_name}")
        print(f"   Dimension: {len(embedding)}")
        return True
    except Exception as e:
        print(f"❌ Embedding model loading failed: {str(e)}")
        return False


def test_api_keys():
    """Test API key configuration."""
    print("\n🔑 Checking API keys...")
    
    openai_key = os.getenv("OPENAI_API_KEY")
    tavily_key = os.getenv("TAVILY_API_KEY")
    
    if not openai_key or openai_key == "your_openai_api_key_here":
        print("⚠️  OpenAI API key not configured (optional for answer generation)")
    else:
        print(f"✅ OpenAI API key configured: {openai_key[:10]}...")
    
    if not tavily_key or tavily_key == "your_tavily_api_key_here":
        print("⚠️  Tavily API key not configured (optional for web search)")
    else:
        print(f"✅ Tavily API key configured: {tavily_key[:10]}...")
    
    return True


def setup_databases():
    """Initialize database schemas."""
    print("\n🔧 Setting up databases...")
    
    try:
        from vector_store import VectorStore
        from graph_store import GraphStore
        
        # Initialize vector store
        print("   Setting up PostgreSQL vector store...")
        vector_store = VectorStore()
        count = vector_store.get_document_count()
        print(f"   ✅ Vector store ready ({count} documents)")
        vector_store.close()
        
        # Initialize graph store
        print("   Setting up Neo4j graph store...")
        graph_store = GraphStore()
        count = graph_store.get_document_count()
        print(f"   ✅ Graph store ready ({count} nodes)")
        graph_store.close()
        
        return True
    except Exception as e:
        print(f"❌ Database setup failed: {str(e)}")
        return False


def main():
    """Run all setup checks."""
    print("=" * 60)
    print("🚀 RAG Battle 2 - Setup & Verification")
    print("=" * 60)
    
    results = {
        "PostgreSQL": test_postgresql(),
        "Neo4j": test_neo4j(),
        "Embedding Model": test_embedding_model(),
        "API Keys": test_api_keys(),
    }
    
    print("\n" + "=" * 60)
    print("📋 Summary")
    print("=" * 60)
    
    for component, status in results.items():
        status_icon = "✅" if status else "❌"
        print(f"{status_icon} {component}")
    
    all_critical_passed = results["PostgreSQL"] and results["Neo4j"] and results["Embedding Model"]
    
    if all_critical_passed:
        print("\n🎉 All critical components ready!")
        print("\n🔧 Initializing databases...")
        if setup_databases():
            print("\n✅ Setup complete! You can now run the application:")
            print("   streamlit run app.py")
        else:
            print("\n⚠️  Database initialization failed. Check errors above.")
            sys.exit(1)
    else:
        print("\n❌ Some critical components failed. Please fix the issues above.")
        sys.exit(1)


if __name__ == "__main__":
    main()
