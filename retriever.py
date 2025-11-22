"""
Multi-Retriever with fallback mechanism and context validation.
Implements Corrective RAG (CRAG) pattern.
"""
import os
from typing import List, Dict, Optional
from dotenv import load_dotenv
from embeddings import EmbeddingService
from vector_store import VectorStore
from graph_store import GraphStore

try:
    from tavily import TavilyClient
    TAVILY_AVAILABLE = True
except ImportError:
    TAVILY_AVAILABLE = False
    print("Warning: Tavily not available for web search")

load_dotenv()


class ContextValidator:
    """Validates the relevance of retrieved context."""
    
    def __init__(self, embedding_service: EmbeddingService):
        self.embedding_service = embedding_service
        self.relevance_threshold = 0.3  # Cosine similarity threshold
    
    def validate_context(self, query: str, documents: List[Dict]) -> List[Dict]:
        """Validate and score documents based on relevance to query."""
        if not documents:
            return []
        
        query_embedding = self.embedding_service.embed_query(query)
        validated_docs = []
        
        for doc in documents:
            doc_embedding = self.embedding_service.embed_text(doc["text"])
            similarity = self.embedding_service.similarity(query_embedding, doc_embedding)
            
            doc["relevance_score"] = similarity
            
            if similarity >= self.relevance_threshold:
                validated_docs.append(doc)
        
        # Sort by relevance
        validated_docs.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
        
        return validated_docs
    
    def is_context_sufficient(self, documents: List[Dict], min_score: float = 0.5) -> bool:
        """Check if retrieved context is sufficient to answer the query."""
        if not documents:
            return False
        
        # Check if at least one document has high relevance
        max_score = max(doc.get("relevance_score", 0) for doc in documents)
        return max_score >= min_score


class MultiRetriever:
    """
    Multi-source retriever with fallback mechanism.
    Retrieval order: Vector DB -> Graph DB -> Web Search
    """
    
    def __init__(
        self,
        embedding_service: EmbeddingService,
        vector_store: VectorStore,
        graph_store: GraphStore
    ):
        self.embedding_service = embedding_service
        self.vector_store = vector_store
        self.graph_store = graph_store
        self.validator = ContextValidator(embedding_service)
        
        # Initialize web search if available
        self.web_search_client = None
        if TAVILY_AVAILABLE:
            tavily_key = os.getenv("TAVILY_API_KEY")
            if tavily_key and tavily_key != "your_tavily_api_key_here":
                try:
                    self.web_search_client = TavilyClient(api_key=tavily_key)
                    print("✓ Web search enabled (Tavily)")
                except Exception as e:
                    print(f"Warning: Could not initialize Tavily: {str(e)}")
    
    def retrieve_from_vector_db(self, query: str, k: int = 5) -> List[Dict]:
        """Retrieve documents from vector database."""
        try:
            query_embedding = self.embedding_service.embed_query(query)
            results = self.vector_store.similarity_search(
                query_embedding,
                k=k,
                threshold=0.0
            )
            
            for doc in results:
                doc["source_type"] = "vector_db"
            
            return results
        except Exception as e:
            print(f"Vector DB retrieval error: {str(e)}")
            return []
    
    def retrieve_from_graph_db(self, query: str, k: int = 5) -> List[Dict]:
        """Retrieve documents from graph database."""
        try:
            results = self.graph_store.search_by_text(query, k=k)
            
            # Enhance with context from surrounding chunks
            for doc in results:
                doc["source_type"] = "graph_db"
                # Get surrounding chunks for better context
                if "id" in doc:
                    context_chunks = self.graph_store.get_context_chunks(doc["id"], context_window=1)
                    if context_chunks:
                        doc["enhanced_text"] = " ".join(context_chunks)
            
            return results
        except Exception as e:
            print(f"Graph DB retrieval error: {str(e)}")
            return []
    
    def retrieve_from_web(self, query: str, k: int = 3) -> List[Dict]:
        """Retrieve information from web search."""
        if not self.web_search_client:
            return []
        
        try:
            response = self.web_search_client.search(query, max_results=k)
            
            web_results = []
            for result in response.get("results", []):
                web_results.append({
                    "text": result.get("content", ""),
                    "metadata": {
                        "source": result.get("url", ""),
                        "title": result.get("title", "")
                    },
                    "source_type": "web_search",
                    "score": result.get("score", 0.0)
                })
            
            return web_results
        except Exception as e:
            print(f"Web search error: {str(e)}")
            return []
    
    def retrieve_with_fallback(
        self,
        query: str,
        k: int = 5,
        use_corrective_rag: bool = True
    ) -> Dict:
        """
        Retrieve documents with fallback mechanism and corrective RAG.
        
        Returns:
            Dict with 'documents', 'sources_used', and 'confidence'
        """
        all_documents = []
        sources_used = []
        
        # Step 1: Try Vector DB
        print("🔍 Searching vector database...")
        vector_docs = self.retrieve_from_vector_db(query, k=k)
        
        if vector_docs:
            validated_vector = self.validator.validate_context(query, vector_docs)
            
            if self.validator.is_context_sufficient(validated_vector):
                all_documents.extend(validated_vector[:k])
                sources_used.append("vector_db")
                print(f"✓ Found {len(validated_vector)} relevant docs in vector DB")
            else:
                # Context not sufficient, add but continue to fallback
                all_documents.extend(validated_vector)
                sources_used.append("vector_db")
                print(f"⚠ Vector DB results insufficient, trying fallback...")
        
        # Step 2: Fallback to Graph DB if needed
        if not self.validator.is_context_sufficient(all_documents) or use_corrective_rag:
            print("🔍 Searching graph database...")
            graph_docs = self.retrieve_from_graph_db(query, k=k)
            
            if graph_docs:
                validated_graph = self.validator.validate_context(query, graph_docs)
                all_documents.extend(validated_graph)
                sources_used.append("graph_db")
                print(f"✓ Found {len(validated_graph)} relevant docs in graph DB")
        
        # Step 3: Fallback to Web Search if still insufficient
        if not self.validator.is_context_sufficient(all_documents):
            print("🔍 Searching the web...")
            web_docs = self.retrieve_from_web(query, k=3)
            
            if web_docs:
                validated_web = self.validator.validate_context(query, web_docs)
                all_documents.extend(validated_web)
                sources_used.append("web_search")
                print(f"✓ Found {len(validated_web)} relevant docs on web")
        
        # Remove duplicates and sort by relevance
        unique_docs = self._deduplicate_documents(all_documents)
        unique_docs.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
        
        # Calculate confidence
        confidence = self._calculate_confidence(unique_docs)
        
        return {
            "documents": unique_docs[:k],
            "sources_used": sources_used,
            "confidence": confidence,
            "total_retrieved": len(unique_docs)
        }
    
    def _deduplicate_documents(self, documents: List[Dict]) -> List[Dict]:
        """Remove duplicate documents based on text similarity."""
        if not documents:
            return []
        
        unique_docs = []
        seen_texts = set()
        
        for doc in documents:
            # Simple deduplication by text prefix
            text_prefix = doc["text"][:100].strip()
            if text_prefix not in seen_texts:
                seen_texts.add(text_prefix)
                unique_docs.append(doc)
        
        return unique_docs
    
    def _calculate_confidence(self, documents: List[Dict]) -> float:
        """Calculate confidence score based on retrieved documents."""
        if not documents:
            return 0.0
        
        # Average of top 3 relevance scores
        top_scores = [
            doc.get("relevance_score", 0) 
            for doc in documents[:3]
        ]
        
        if not top_scores:
            return 0.0
        
        return sum(top_scores) / len(top_scores)


if __name__ == "__main__":
    # Test the retriever
    print("Testing retriever components...")
