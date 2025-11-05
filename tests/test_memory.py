"""Test suite for memory management."""
import pytest
import asyncio
from src.memory import MemoryManager


class TestMemoryManager:
    """Test memory management functionality."""
    
    @pytest.mark.asyncio
    async def test_short_term_memory(self):
        """Test short-term memory operations."""
        manager = MemoryManager()
        
        await manager.store_short_term("key1", "value1")
        result = await manager.retrieve_short_term("key1")
        
        assert result == "value1"
    
    @pytest.mark.asyncio
    async def test_short_term_memory_returns_none_for_missing_key(self):
        """Test short-term memory returns None for missing keys."""
        manager = MemoryManager()
        
        result = await manager.retrieve_short_term("nonexistent")
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_long_term_memory(self):
        """Test long-term memory operations."""
        manager = MemoryManager()
        
        await manager.store_long_term("session1", {"data": "test1"})
        await manager.store_long_term("session1", {"data": "test2"})
        
        memories = await manager.retrieve_long_term("session1")
        
        assert len(memories) == 2
        assert memories[0]["content"]["data"] == "test1"
        assert memories[1]["content"]["data"] == "test2"
    
    @pytest.mark.asyncio
    async def test_long_term_memory_limit(self):
        """Test long-term memory respects limit parameter."""
        manager = MemoryManager()
        
        for i in range(10):
            await manager.store_long_term("session2", {"data": f"test{i}"})
        
        memories = await manager.retrieve_long_term("session2", limit=5)
        
        assert len(memories) == 5
        # Should return the most recent 5
        assert memories[-1]["content"]["data"] == "test9"
    
    @pytest.mark.asyncio
    async def test_metadata_operations(self):
        """Test metadata storage and retrieval."""
        manager = MemoryManager()
        
        metadata = {"type": "workflow", "version": "1.0"}
        await manager.store_metadata("workflow1", metadata)
        
        retrieved = await manager.retrieve_metadata("workflow1")
        
        assert retrieved["type"] == "workflow"
        assert retrieved["version"] == "1.0"
        assert "updated_at" in retrieved
    
    @pytest.mark.asyncio
    async def test_memory_stats(self):
        """Test memory statistics."""
        manager = MemoryManager()
        
        await manager.store_short_term("key1", "value1")
        await manager.store_short_term("key2", "value2")
        await manager.store_long_term("session1", {"data": "test"})
        
        stats = manager.get_stats()
        
        assert stats["short_term_count"] == 2
        assert stats["long_term_sessions"] == 1
        assert stats["total_entries"] == 1
    
    @pytest.mark.asyncio
    async def test_concurrent_memory_operations(self):
        """Test concurrent memory operations are safe."""
        manager = MemoryManager()
        
        async def store_many(session_id: str, count: int):
            for i in range(count):
                await manager.store_long_term(session_id, {"index": i})
        
        # Store concurrently from multiple sessions
        await asyncio.gather(
            store_many("session1", 10),
            store_many("session2", 10),
            store_many("session3", 10)
        )
        
        stats = manager.get_stats()
        assert stats["long_term_sessions"] == 3
        assert stats["total_entries"] == 30

