import asyncio
import json
import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
import hashlib

logger = logging.getLogger(__name__)

class MemoryStore:
    """Store and retrieve memories/context"""
    
    def __init__(self, config: dict):
        self.config = config
        self.db_path = Path("data/memory.db")
        self.vector_store = None
        self.connection = None
        
    async def initialize(self):
        """Initialize memory store"""
        logger.info("[INIT] Initializing memory store")
        
        # Create data directory
        self.db_path.parent.mkdir(exist_ok=True)
        
        # Initialize SQLite database
        self.connection = sqlite3.connect(self.db_path)
        self._create_tables()
        
        # Initialize vector store if enabled
        if self.config.get('vector_store', True):
            await self._init_vector_store()
        
        logger.info("[OK] Memory store initialized")
        return True
    
    def _create_tables(self):
        """Create database tables"""
        cursor = self.connection.cursor()
        
        # Interactions table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS interactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            command TEXT NOT NULL,
            intent TEXT,
            response TEXT,
            context TEXT,
            actions TEXT,
            embedding BLOB
        )
        """)
        
        # Habits table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS habits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pattern TEXT NOT NULL,
            action TEXT NOT NULL,
            context TEXT,
            frequency INTEGER DEFAULT 1,
            last_used TEXT,
            created TEXT NOT NULL
        )
        """)
        
        # Macros table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS macros (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            trigger TEXT NOT NULL,
            actions TEXT NOT NULL,
            description TEXT,
            created TEXT NOT NULL,
            last_used TEXT
        )
        """)
        
        self.connection.commit()
    
    async def _init_vector_store(self):
        """Initialize vector store for semantic search"""
        try:
            import chromadb
            from chromadb.config import Settings
            
            self.chroma_client = chromadb.Client(Settings(
                persist_directory="data/chroma",
                chroma_db_impl="duckdb+parquet"
            ))
            
            # Create or get collection
            self.collection = self.chroma_client.get_or_create_collection(
                name="omnidesk_memories",
                metadata={"description": "Omnidesk AI memory store"}
            )
            
            logger.info("[OK] Vector store initialized")
            
        except ImportError:
            logger.warning("ChromaDB not available, vector search disabled")
            self.vector_store = False
    
    async def store_interaction(self, command: str, analysis: Dict[str, Any], context: Dict[str, Any]):
        """Store an interaction"""
        timestamp = datetime.now().isoformat()
        
        cursor = self.connection.cursor()
        cursor.execute("""
        INSERT INTO interactions (timestamp, command, intent, response, context, actions)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (
            timestamp,
            command,
            analysis.get('intent', ''),
            analysis.get('response', ''),
            json.dumps(context),
            json.dumps(analysis.get('actions', []))
        ))
        
        self.connection.commit()
        
        # Also store in vector store if enabled
        if hasattr(self, 'collection'):
            try:
                # Create embedding ID
                embed_id = hashlib.md5(f"{timestamp}{command}".encode()).hexdigest()
                
                # Store in vector DB
                self.collection.add(
                    documents=[command],
                    metadatas=[{
                        "timestamp": timestamp,
                        "intent": analysis.get('intent', ''),
                        "response": analysis.get('response', ''),
                        "context": json.dumps(context)
                    }],
                    ids=[embed_id]
                )
            except Exception as e:
                logger.debug(f"Failed to store in vector DB: {e}")
        
        logger.debug(f"Stored interaction: {command[:50]}...")
    
    async def get_recent_interactions(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent interactions"""
        cursor = self.connection.cursor()
        cursor.execute("""
        SELECT timestamp, command, intent, response, context, actions
        FROM interactions
        ORDER BY timestamp DESC
        LIMIT ?
        """, (limit,))
        
        rows = cursor.fetchall()
        interactions = []
        
        for row in rows:
            interactions.append({
                'timestamp': row[0],
                'command': row[1],
                'intent': row[2],
                'response': row[3],
                'context': json.loads(row[4]) if row[4] else {},
                'actions': json.loads(row[5]) if row[5] else []
            })
        
        return interactions
    
    async def search_memories(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search memories semantically"""
        results = []
        
        # Try vector search first
        if hasattr(self, 'collection'):
            try:
                vector_results = self.collection.query(
                    query_texts=[query],
                    n_results=limit
                )
                
                for i, doc in enumerate(vector_results['documents'][0]):
                    results.append({
                        'command': doc,
                        'metadata': vector_results['metadatas'][0][i],
                        'score': vector_results['distances'][0][i] if 'distances' in vector_results else 0
                    })
                
                return results
                
            except Exception as e:
                logger.debug(f"Vector search failed: {e}")
        
        # Fallback to keyword search in SQLite
        cursor = self.connection.cursor()
        cursor.execute("""
        SELECT timestamp, command, intent, response
        FROM interactions
        WHERE command LIKE ? OR intent LIKE ?
        ORDER BY timestamp DESC
        LIMIT ?
        """, (f"%{query}%", f"%{query}%", limit))
        
        rows = cursor.fetchall()
        for row in rows:
            results.append({
                'timestamp': row[0],
                'command': row[1],
                'intent': row[2],
                'response': row[3]
            })
        
        return results
    
    async def learn_habit(self, pattern: str, action: str, context: Dict[str, Any]):
        """Learn a user habit"""
        timestamp = datetime.now().isoformat()
        
        cursor = self.connection.cursor()
        
        # Check if habit exists
        cursor.execute("SELECT id, frequency FROM habits WHERE pattern = ? AND action = ?", 
                      (pattern, action))
        row = cursor.fetchone()
        
        if row:
            # Update existing habit
            habit_id, frequency = row
            cursor.execute("""
            UPDATE habits 
            SET frequency = ?, last_used = ?, context = ?
            WHERE id = ?
            """, (frequency + 1, timestamp, json.dumps(context), habit_id))
        else:
            # Insert new habit
            cursor.execute("""
            INSERT INTO habits (pattern, action, context, frequency, last_used, created)
            VALUES (?, ?, ?, ?, ?, ?)
            """, (pattern, action, json.dumps(context), 1, timestamp, timestamp))
        
        self.connection.commit()
        logger.info(f"Learned habit: {pattern} -> {action}")
    
    async def create_macro(self, name: str, trigger: str, actions: List[Dict[str, Any]], description: str = ""):
        """Create a user macro"""
        timestamp = datetime.now().isoformat()
        
        cursor = self.connection.cursor()
        cursor.execute("""
        INSERT OR REPLACE INTO macros (name, trigger, actions, description, created, last_used)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (name, trigger, json.dumps(actions), description, timestamp, timestamp))
        
        self.connection.commit()
        logger.info(f"Created macro: {name}")
    
    async def get_macro(self, trigger: str) -> Optional[Dict[str, Any]]:
        """Get macro by trigger"""
        cursor = self.connection.cursor()
        cursor.execute("SELECT name, actions, description FROM macros WHERE trigger = ?", (trigger,))
        row = cursor.fetchone()
        
        if row:
            return {
                'name': row[0],
                'actions': json.loads(row[1]),
                'description': row[2]
            }
        return None
    
    async def shutdown(self):
        """Shutdown memory store"""
        if self.connection:
            self.connection.close()
        
        if hasattr(self, 'chroma_client'):
            self.chroma_client.persist()
        
        logger.info("Memory store shutdown")