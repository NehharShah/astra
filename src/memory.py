"""Stateful memory management system."""
from typing import Any, Dict, List, Optional
from datetime import datetime
from collections import defaultdict


class MemoryManager:
    """Simple in-memory store for stateful agent memory."""
    
    def __init__(self):
        self.short_term: Dict[str, Any] = {}
        self.long_term: Dict[str, List[Dict]] = defaultdict(list)
        self.metadata: Dict[str, Dict] = {}
        
    async def store_short_term(self, key: str, value: Any):
        """Store in short-term memory."""
        self.short_term[key] = {
            "value": value,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    async def retrieve_short_term(self, key: str) -> Optional[Any]:
        """Retrieve from short-term memory."""
        data = self.short_term.get(key)
        return data["value"] if data else None
    
    async def store_long_term(self, session_id: str, memory: Dict[str, Any]):
        """Store in long-term memory."""
        self.long_term[session_id].append({
            "content": memory,
            "timestamp": datetime.utcnow().isoformat()
        })
        
    async def retrieve_long_term(self, session_id: str, limit: int = 10) -> List[Dict]:
        """Retrieve from long-term memory."""
        memories = self.long_term.get(session_id, [])
        return memories[-limit:]
    
    async def store_metadata(self, key: str, metadata: Dict[str, Any]):
        """Store metadata."""
        self.metadata[key] = {
            **metadata,
            "updated_at": datetime.utcnow().isoformat()
        }
        
    async def retrieve_metadata(self, key: str) -> Optional[Dict]:
        """Retrieve metadata."""
        return self.metadata.get(key)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get memory statistics."""
        return {
            "short_term_count": len(self.short_term),
            "long_term_sessions": len(self.long_term),
            "total_entries": sum(len(v) for v in self.long_term.values())
        }

