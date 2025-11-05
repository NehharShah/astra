"""Test suite for resilience patterns."""
import pytest
import asyncio
import time
from src.resilience import CircuitBreaker, CircuitState, retry_with_backoff, RateLimiter, CacheManager


class TestCircuitBreaker:
    """Test circuit breaker functionality."""
    
    @pytest.mark.asyncio
    async def test_circuit_remains_closed_on_success(self):
        """Circuit should remain closed when calls succeed."""
        cb = CircuitBreaker(failure_threshold=3)
        
        async def successful_call():
            return "success"
        
        result = await cb.call(successful_call)
        assert result == "success"
        assert cb.state == CircuitState.CLOSED
        assert cb.failure_count == 0
    
    @pytest.mark.asyncio
    async def test_circuit_opens_after_threshold(self):
        """Circuit should open after reaching failure threshold."""
        cb = CircuitBreaker(failure_threshold=3)
        
        async def failing_call():
            raise Exception("Service error")
        
        # Fail 3 times
        for _ in range(3):
            with pytest.raises(Exception):
                await cb.call(failing_call)
        
        assert cb.state == CircuitState.OPEN
        assert cb.failure_count == 3
    
    @pytest.mark.asyncio
    async def test_circuit_rejects_when_open(self):
        """Circuit should reject calls when open."""
        cb = CircuitBreaker(failure_threshold=2)
        
        async def failing_call():
            raise Exception("Service error")
        
        # Open the circuit
        for _ in range(2):
            with pytest.raises(Exception):
                await cb.call(failing_call)
        
        # Next call should be rejected
        with pytest.raises(Exception, match="Circuit breaker is OPEN"):
            await cb.call(failing_call)
    
    @pytest.mark.asyncio
    async def test_circuit_half_open_after_timeout(self):
        """Circuit should enter half-open state after recovery timeout."""
        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0.1)
        
        async def failing_call():
            raise Exception("Service error")
        
        # Open the circuit
        for _ in range(2):
            with pytest.raises(Exception):
                await cb.call(failing_call)
        
        assert cb.state == CircuitState.OPEN
        
        # Wait for recovery timeout
        await asyncio.sleep(0.15)
        
        # Should transition to half-open and allow a test call
        async def successful_call():
            return "recovered"
        
        result = await cb.call(successful_call)
        assert result == "recovered"
        assert cb.state == CircuitState.CLOSED


class TestRetryWithBackoff:
    """Test retry logic."""
    
    @pytest.mark.asyncio
    async def test_retry_succeeds_on_first_attempt(self):
        """Should succeed immediately if first call works."""
        call_count = 0
        
        @retry_with_backoff(max_retries=3)
        async def successful_call():
            nonlocal call_count
            call_count += 1
            return "success"
        
        result = await successful_call()
        assert result == "success"
        assert call_count == 1
    
    @pytest.mark.asyncio
    async def test_retry_eventually_succeeds(self):
        """Should retry and eventually succeed."""
        call_count = 0
        
        @retry_with_backoff(max_retries=3, base_delay=0.01)
        async def eventually_successful():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception("Temporary failure")
            return "success"
        
        result = await eventually_successful()
        assert result == "success"
        assert call_count == 3
    
    @pytest.mark.asyncio
    async def test_retry_exhausts_attempts(self):
        """Should fail after exhausting all retries."""
        call_count = 0
        
        @retry_with_backoff(max_retries=2, base_delay=0.01)
        async def always_fails():
            nonlocal call_count
            call_count += 1
            raise Exception("Permanent failure")
        
        with pytest.raises(Exception, match="Permanent failure"):
            await always_fails()
        
        assert call_count == 3  # Initial + 2 retries


class TestRateLimiter:
    """Test rate limiting functionality."""
    
    @pytest.mark.asyncio
    async def test_rate_limiter_allows_within_limit(self):
        """Should allow calls within rate limit."""
        limiter = RateLimiter(max_calls=3, time_window=1.0)
        
        assert await limiter.acquire() is True
        assert await limiter.acquire() is True
        assert await limiter.acquire() is True
    
    @pytest.mark.asyncio
    async def test_rate_limiter_blocks_over_limit(self):
        """Should block calls exceeding rate limit."""
        limiter = RateLimiter(max_calls=2, time_window=1.0)
        
        assert await limiter.acquire() is True
        assert await limiter.acquire() is True
        assert await limiter.acquire() is False
    
    @pytest.mark.asyncio
    async def test_rate_limiter_resets_after_window(self):
        """Should allow calls again after time window."""
        limiter = RateLimiter(max_calls=2, time_window=0.1)
        
        assert await limiter.acquire() is True
        assert await limiter.acquire() is True
        assert await limiter.acquire() is False
        
        await asyncio.sleep(0.15)
        
        assert await limiter.acquire() is True


class TestCacheManager:
    """Test caching functionality."""
    
    def test_cache_set_and_get(self):
        """Should store and retrieve cached values."""
        cache = CacheManager()
        
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
    
    def test_cache_expiry(self):
        """Should expire cached values after TTL."""
        cache = CacheManager(default_ttl=0.1)
        
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
        
        time.sleep(0.15)
        assert cache.get("key1") is None
    
    def test_cache_invalidate(self):
        """Should invalidate specific keys."""
        cache = CacheManager()
        
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        
        cache.invalidate("key1")
        
        assert cache.get("key1") is None
        assert cache.get("key2") == "value2"
    
    def test_cache_clear(self):
        """Should clear all cache entries."""
        cache = CacheManager()
        
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        
        cache.clear()
        
        assert cache.get("key1") is None
        assert cache.get("key2") is None
    
    def test_cache_stats(self):
        """Should provide cache statistics."""
        cache = CacheManager()
        
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        
        stats = cache.get_stats()
        assert stats["entries"] == 2
        assert stats["memory_estimate_kb"] > 0

