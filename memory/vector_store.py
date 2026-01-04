import asyncio
import logging
import json
from typing import Dict, Any, List, Optional
from pathlib import Path
import numpy as np

logger = logging.getLogger(__name__)

class VectorStore:
    """Vector storage for semantic search"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.embeddings = {}
        self.metadata = {}
        self.vector_db = None
        self.embedding_model = None
        
    async def initialize(self):
        """Initialize vector store"""
        logger.info("Initializing vector store")
        
        # Create data directory
        data_dir = Path("data/vectors")
        data_dir.mkdir(parents=True, exist_ok=True)
        
        # Try to load existing vectors
        vector_file = data_dir / "embeddings.npz"
        metadata_file = data_dir / "metadata.json"
        
        if vector_file.exists() and metadata_file.exists():
            try:
                # Load embeddings
                with np.load(vector_file) as data:
                    for key in data.files:
                        self.embeddings[key] = data[key]
                
                # Load metadata
                with open(metadata_file, 'r') as f:
                    self.metadata = json.load(f)
                
                logger.info(f"Loaded {len(self.embeddings)} vectors from disk")
            except Exception as e:
                logger.error(f"Failed to load vector store: {e}")
        
        # Initialize embedding model if available
        await self._init_embedding_model()
        
        logger.info("Vector store initialized")
        return True
    
    async def _init_embedding_model(self):
        """Initialize embedding model"""
        try:
            from sentence_transformers import SentenceTransformer
            
            # Use a small model for local use
            model_name = self.config.get('embedding_model', 'all-MiniLM-L6-v2')
            self.embedding_model = SentenceTransformer(model_name)
            
            logger.info(f"Embedding model loaded: {model_name}")
            return True
            
        except ImportError:
            logger.warning("SentenceTransformers not available, using simple embeddings")
            return False
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            return False
    
    async def create_embedding(self, text: str) -> Optional[np.ndarray]:
        """Create embedding for text"""
        if not text or not text.strip():
            return None
        
        if self.embedding_model:
            # Use SentenceTransformers
            try:
                embedding = self.embedding_model.encode(text)
                return embedding
            except Exception as e:
                logger.error(f"Embedding failed: {e}")
                return None
        else:
            # Simple bag-of-words embedding (fallback)
            words = text.lower().split()
            unique_words = list(set(words))
            embedding = np.zeros(len(unique_words))
            
            for word in words:
                if word in unique_words:
                    embedding[unique_words.index(word)] += 1
            
            # Normalize
            norm = np.linalg.norm(embedding)
            if norm > 0:
                embedding = embedding / norm
            
            return embedding
    
    async def store(self, key: str, text: str, metadata: Dict[str, Any] = None):
        """Store text with embedding"""
        embedding = await self.create_embedding(text)
        
        if embedding is not None:
            self.embeddings[key] = embedding
            
            if metadata is None:
                metadata = {}
            
            self.metadata[key] = {
                'text': text,
                'metadata': metadata,
                'timestamp': asyncio.get_event_loop().time()
            }
            
            logger.debug(f"Stored vector for key: {key}")
    
    async def search(self, query: str, top_k: int = 5, threshold: float = 0.5) -> List[Dict[str, Any]]:
        """Search for similar texts"""
        query_embedding = await self.create_embedding(query)
        
        if query_embedding is None:
            return []
        
        results = []
        
        for key, embedding in self.embeddings.items():
            # Calculate similarity (cosine similarity)
            similarity = self._cosine_similarity(query_embedding, embedding)
            
            if similarity >= threshold:
                results.append({
                    'key': key,
                    'similarity': similarity,
                    'text': self.metadata.get(key, {}).get('text', ''),
                    'metadata': self.metadata.get(key, {}).get('metadata', {})
                })
        
        # Sort by similarity (highest first)
        results.sort(key=lambda x: x['similarity'], reverse=True)
        
        return results[:top_k]
    
    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors"""
        # Handle different vector dimensions
        min_dim = min(len(vec1), len(vec2))
        vec1_slice = vec1[:min_dim]
        vec2_slice = vec2[:min_dim]
        
        dot_product = np.dot(vec1_slice, vec2_slice)
        norm1 = np.linalg.norm(vec1_slice)
        norm2 = np.linalg.norm(vec2_slice)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    async def semantic_search(self, query: str, context: Dict[str, Any] = None, 
                            top_k: int = 3) -> List[Dict[str, Any]]:
        """Semantic search with context awareness"""
        # Enhance query with context
        enhanced_query = query
        
        if context:
            # Add relevant context to query
            if 'active_window' in context and context['active_window']:
                enhanced_query += f" {context['active_window']}"
            
            if 'time' in context:
                enhanced_query += f" {context['time']}"
        
        # Search for similar past interactions
        results = await self.search(enhanced_query, top_k=top_k)
        
        # Filter and rank results
        filtered_results = []
        for result in results:
            # Check if result is relevant to current context
            if self._is_relevant(result, context):
                filtered_results.append(result)
        
        return filtered_results
    
    def _is_relevant(self, result: Dict[str, Any], context: Dict[str, Any]) -> bool:
        """Check if search result is relevant to current context"""
        if not context:
            return True
        
        metadata = result.get('metadata', {})
        
        # Check time relevance (if time context exists)
        if 'timestamp' in metadata and 'time' in context:
            result_time = metadata.get('timestamp')
            # Simple time relevance check (within 24 hours)
            current_time = asyncio.get_event_loop().time()
            if abs(current_time - result_time) > 86400:  # 24 hours
                return False
        
        # Check application/context relevance
        if 'active_window' in context and context['active_window']:
            result_context = metadata.get('context', {})
            result_window = result_context.get('active_window', '')
            
            if result_window and context['active_window']:
                # Check if windows are similar
                window_similarity = self._window_similarity(
                    context['active_window'], 
                    result_window
                )
                if window_similarity < 0.3:
                    return False
        
        return True
    
    def _window_similarity(self, window1: str, window2: str) -> float:
        """Calculate similarity between window titles"""
        if not window1 or not window2:
            return 0.0
        
        # Simple word overlap similarity
        words1 = set(window1.lower().split())
        words2 = set(window2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        return intersection / union if union > 0 else 0.0
    
    async def save(self):
        """Save vectors to disk"""
        try:
            data_dir = Path("data/vectors")
            data_dir.mkdir(parents=True, exist_ok=True)
            
            # Save embeddings
            if self.embeddings:
                np.savez(data_dir / "embeddings.npz", **self.embeddings)
            
            # Save metadata
            if self.metadata:
                with open(data_dir / "metadata.json", 'w') as f:
                    json.dump(self.metadata, f, indent=2)
            
            logger.info(f"Saved {len(self.embeddings)} vectors to disk")
            
        except Exception as e:
            logger.error(f"Failed to save vector store: {e}")
    
    async def clear(self):
        """Clear all vectors"""
        self.embeddings.clear()
        self.metadata.clear()
        logger.info("Vector store cleared")
    
    async def shutdown(self):
        """Shutdown vector store"""
        await self.save()
        logger.info("Vector store shutdown")