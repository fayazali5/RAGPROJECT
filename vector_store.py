"""
PostgreSQL Vector Store using pgvector extension on Neon DB.
"""
import os
import psycopg2
from psycopg2.extras import execute_values
from typing import List, Dict, Tuple
from dotenv import load_dotenv

load_dotenv()


class VectorStore:
    """PostgreSQL vector store with pgvector extension."""
    
    def __init__(self):
        self.database_url = os.getenv("DATABASE_URL")
        self.connection = None
        self.embedding_dim = 384  # all-MiniLM-L6-v2 dimension
        self._connect()
        self._initialize_db()
    
    def _connect(self):
        """Establish database connection."""
        try:
            self.connection = psycopg2.connect(self.database_url)
            print("✓ Connected to PostgreSQL (Neon DB)")
        except Exception as e:
            raise Exception(f"Failed to connect to database: {str(e)}")
    
    def _initialize_db(self):
        """Create tables and enable pgvector extension."""
        try:
            with self.connection.cursor() as cursor:
                # Enable pgvector extension
                cursor.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                
                # Create documents table
                cursor.execute(f"""
                    CREATE TABLE IF NOT EXISTS documents (
                        id SERIAL PRIMARY KEY,
                        text TEXT NOT NULL,
                        embedding vector({self.embedding_dim}),
                        metadata JSONB,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                # Create index for faster similarity search
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS documents_embedding_idx 
                    ON documents USING ivfflat (embedding vector_cosine_ops)
                    WITH (lists = 100);
                """)
                
                self.connection.commit()
                print("✓ Database initialized with pgvector")
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Failed to initialize database: {str(e)}")
    
    def add_documents(self, documents: List[Dict], embeddings: List[List[float]]):
        """Add documents with embeddings to the vector store."""
        try:
            with self.connection.cursor() as cursor:
                data = [
                    (
                        doc["text"],
                        embeddings[idx],
                        psycopg2.extras.Json(doc.get("metadata", {}))
                    )
                    for idx, doc in enumerate(documents)
                ]
                
                execute_values(
                    cursor,
                    """
                    INSERT INTO documents (text, embedding, metadata)
                    VALUES %s
                    """,
                    data,
                    template="(%s, %s::vector, %s)"
                )
                
                self.connection.commit()
                print(f"✓ Added {len(documents)} documents to vector store")
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Failed to add documents: {str(e)}")
    
    def similarity_search(
        self,
        query_embedding: List[float],
        k: int = 5,
        threshold: float = 0.0
    ) -> List[Dict]:
        """Search for similar documents using cosine similarity."""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    f"""
                    SELECT 
                        id,
                        text,
                        metadata,
                        1 - (embedding <=> %s::vector) as similarity
                    FROM documents
                    WHERE 1 - (embedding <=> %s::vector) > %s
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s;
                    """,
                    (query_embedding, query_embedding, threshold, query_embedding, k)
                )
                
                results = cursor.fetchall()
                
                return [
                    {
                        "id": row[0],
                        "text": row[1],
                        "metadata": row[2],
                        "similarity": float(row[3])
                    }
                    for row in results
                ]
        except Exception as e:
            raise Exception(f"Similarity search failed: {str(e)}")
    
    def clear_documents(self):
        """Clear all documents from the store."""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("DELETE FROM documents;")
                self.connection.commit()
                print("✓ Cleared all documents from vector store")
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Failed to clear documents: {str(e)}")
    
    def get_document_count(self) -> int:
        """Get total number of documents in the store."""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) FROM documents;")
                count = cursor.fetchone()[0]
                return count
        except Exception as e:
            raise Exception(f"Failed to get document count: {str(e)}")
    
    def close(self):
        """Close database connection."""
        if self.connection:
            self.connection.close()
            print("✓ Database connection closed")


if __name__ == "__main__":
    # Test the vector store
    store = VectorStore()
    count = store.get_document_count()
    print(f"Documents in store: {count}")
    store.close()
