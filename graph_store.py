"""
Neo4j Graph Store for storing documents as graph relationships.
"""
import os
from typing import List, Dict
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()


class GraphStore:
    """Neo4j graph database for document storage and retrieval."""
    
    def __init__(self):
        self.uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        self.user = os.getenv("NEO4J_USER", "neo4j")
        self.password = os.getenv("NEO4J_PASSWORD", "password")
        self.driver = None
        self._connect()
        self._initialize_schema()
    
    def _connect(self):
        """Establish connection to Neo4j."""
        try:
            self.driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password)
            )
            # Test connection
            with self.driver.session() as session:
                session.run("RETURN 1")
            print("✓ Connected to Neo4j")
        except Exception as e:
            raise Exception(f"Failed to connect to Neo4j: {str(e)}")
    
    def _initialize_schema(self):
        """Create indexes and constraints."""
        try:
            with self.driver.session() as session:
                # Create constraint on Document id
                session.run("""
                    CREATE CONSTRAINT document_id IF NOT EXISTS
                    FOR (d:Document) REQUIRE d.id IS UNIQUE
                """)
                
                # Create index on chunk_id
                session.run("""
                    CREATE INDEX chunk_id_index IF NOT EXISTS
                    FOR (d:Document) ON (d.chunk_id)
                """)
                
                # Create full-text search index
                session.run("""
                    CREATE FULLTEXT INDEX document_text IF NOT EXISTS
                    FOR (d:Document) ON EACH [d.text]
                """)
                
                print("✓ Neo4j schema initialized")
        except Exception as e:
            raise Exception(f"Failed to initialize schema: {str(e)}")
    
    def add_documents(self, documents: List[Dict]):
        """Add documents to the graph database, skipping duplicates."""
        added_count = 0
        skipped_count = 0
        
        with self.driver.session() as session:
            for idx, doc in enumerate(documents):
                try:
                    metadata = doc.get("metadata", {})
                    doc_id = f"{metadata.get('source', 'unknown')}_{idx}"
                    
                    # Use MERGE to handle duplicates gracefully
                    session.run("""
                        MERGE (d:Document {id: $id})
                        ON CREATE SET 
                            d.text = $text,
                            d.source = $source,
                            d.chunk_id = $chunk_id,
                            d.file_path = $file_path
                        ON MATCH SET
                            d.text = $text
                    """, {
                        "id": doc_id,
                        "text": doc["text"],
                        "source": metadata.get("source", "unknown"),
                        "chunk_id": metadata.get("chunk_id", idx),
                        "file_path": metadata.get("file_path", "")
                    })
                    
                    # Create relationships between consecutive chunks
                    if idx > 0 and metadata.get("source") == documents[idx-1].get("metadata", {}).get("source"):
                        prev_id = f"{documents[idx-1].get('metadata', {}).get('source', 'unknown')}_{idx-1}"
                        curr_id = doc_id
                        
                        session.run("""
                            MATCH (prev:Document {id: $prev_id})
                            MATCH (curr:Document {id: $curr_id})
                            MERGE (prev)-[:NEXT_CHUNK]->(curr)
                        """, {"prev_id": prev_id, "curr_id": curr_id})
                    
                    added_count += 1
                    
                except Exception as e:
                    # Skip individual document errors and continue
                    skipped_count += 1
                    print(f"⚠ Skipped document {idx}: {str(e)[:100]}")
                    continue
        
        if added_count > 0:
            print(f"✓ Added/Updated {added_count} documents to graph store")
        if skipped_count > 0:
            print(f"⚠ Skipped {skipped_count} duplicate documents")
    
    def search_by_text(self, query: str, k: int = 5) -> List[Dict]:
        """Search documents using full-text search."""
        try:
            with self.driver.session() as session:
                result = session.run("""
                    CALL db.index.fulltext.queryNodes('document_text', $query)
                    YIELD node, score
                    RETURN node.id AS id, node.text AS text, 
                           node.source AS source, score
                    ORDER BY score DESC
                    LIMIT $k
                """, {"query": query, "k": k})
                
                documents = []
                for record in result:
                    documents.append({
                        "id": record["id"],
                        "text": record["text"],
                        "metadata": {"source": record["source"]},
                        "score": record["score"]
                    })
                
                return documents
        except Exception as e:
            raise Exception(f"Graph search failed: {str(e)}")
    
    def get_context_chunks(self, document_id: str, context_window: int = 2) -> List[str]:
        """Get surrounding chunks for better context."""
        try:
            with self.driver.session() as session:
                result = session.run("""
                    MATCH path = (d:Document {id: $doc_id})-[:NEXT_CHUNK*0..%d]->()
                    RETURN nodes(path) AS chunks
                    LIMIT 1
                """ % context_window, {"doc_id": document_id})
                
                record = result.single()
                if record:
                    chunks = [node["text"] for node in record["chunks"]]
                    return chunks
                return []
        except Exception as e:
            print(f"Warning: Failed to get context chunks: {str(e)}")
            return []
    
    def clear_documents(self):
        """Clear all documents from the graph."""
        try:
            with self.driver.session() as session:
                session.run("MATCH (d:Document) DETACH DELETE d")
                print("✓ Cleared all documents from graph store")
        except Exception as e:
            raise Exception(f"Failed to clear documents: {str(e)}")
    
    def get_document_count(self) -> int:
        """Get total number of documents in the graph."""
        try:
            with self.driver.session() as session:
                result = session.run("MATCH (d:Document) RETURN count(d) AS count")
                count = result.single()["count"]
                return count
        except Exception as e:
            raise Exception(f"Failed to get document count: {str(e)}")
    
    def close(self):
        """Close database connection."""
        if self.driver:
            self.driver.close()
            print("✓ Neo4j connection closed")


if __name__ == "__main__":
    # Test the graph store
    try:
        store = GraphStore()
        count = store.get_document_count()
        print(f"Documents in graph: {count}")
        store.close()
    except Exception as e:
        print(f"Error: {str(e)}")
