"""Production-grade resilience patterns: circuit breaker, retry, rate limiting."""
import asyncio
import time
from typing import Callable, Any, Optional
from collections import deque
from enum import Enum
import functools


class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"  # Normal operation
    OPEN = "open"      # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if service recovered


class CircuitBreaker:
    """Circuit breaker pattern to prevent cascading failures."""
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        expected_exception: type = Exception
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        
        self.failure_count = 0
        self.last_failure_time: Optional[float] = None
        self.state = CircuitState.CLOSED
    
    def _should_attempt_reset(self) -> bool:
        """Check if we should attempt to reset the circuit."""
        return (
            self.state == CircuitState.OPEN
            and self.last_failure_time is not None
            and time.time() - self.last_failure_time >= self.recovery_timeout
        )
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection."""
        if self._should_attempt_reset():
            self.state = CircuitState.HALF_OPEN
            self.failure_count = 0
        
        if self.state == CircuitState.OPEN:
            raise Exception(f"Circuit breaker is OPEN. Service unavailable.")
        
        try:
            result = await func(*args, **kwargs) if asyncio.iscoroutinefunction(func) else func(*args, **kwargs)
            
            # Success - reset on half-open, stay closed
            if self.state == CircuitState.HALF_OPEN:
                self.state = CircuitState.CLOSED
            self.failure_count = 0
            return result
            
        except self.expected_exception as e:
            self.failure_count += 1
            self.last_failure_time = time.time()
            
            if self.failure_count >= self.failure_threshold:
                self.state = CircuitState.OPEN
            
            raise


def retry_with_backoff(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exponential_base: float = 2.0
):
    """Decorator for exponential backoff retry logic."""
    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    if asyncio.iscoroutinefunction(func):
                        return await func(*args, **kwargs)
                    return func(*args, **kwargs)
                    
                except Exception as e:
                    last_exception = e
                    
                    if attempt == max_retries:
                        raise
                    
                    # Calculate backoff delay
                    delay = min(base_delay * (exponential_base ** attempt), max_delay)
                    await asyncio.sleep(delay)
            
            raise last_exception
        
        return wrapper
    return decorator


class RateLimiter:
    """Token bucket rate limiter for API throttling."""
    
    def __init__(self, max_calls: int, time_window: float):
        self.max_calls = max_calls
        self.time_window = time_window
        self.calls: deque = deque()
    
    async def acquire(self) -> bool:
        """Attempt to acquire a token. Returns True if allowed, False if rate limited."""
        now = time.time()
        
        # Remove old calls outside the time window
        while self.calls and self.calls[0] <= now - self.time_window:
            self.calls.popleft()
        
        if len(self.calls) < self.max_calls:
            self.calls.append(now)
            return True
        
        return False
    
    def get_retry_after(self) -> float:
        """Get seconds until next call is allowed."""
        if not self.calls:
            return 0.0
        
        oldest_call = self.calls[0]
        return max(0.0, self.time_window - (time.time() - oldest_call))


class CacheManager:
    """Simple in-memory cache with TTL support."""
    
    def __init__(self, default_ttl: float = 300.0):
        self.cache: dict = {}
        self.default_ttl = default_ttl
    
    def get(self, key: str) -> Optional[Any]:
        """Get cached value if not expired."""
        if key not in self.cache:
            return None
        
        value, expiry = self.cache[key]
        if time.time() > expiry:
            del self.cache[key]
            return None
        
        return value
    
    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        """Set cached value with TTL."""
        ttl = ttl if ttl is not None else self.default_ttl
        expiry = time.time() + ttl
        self.cache[key] = (value, expiry)
    
    def invalidate(self, key: str) -> None:
        """Remove key from cache."""
        self.cache.pop(key, None)
    
    def clear(self) -> None:
        """Clear all cache."""
        self.cache.clear()
    
    def get_stats(self) -> dict:
        """Get cache statistics."""
        return {
            "entries": len(self.cache),
            "memory_estimate_kb": sum(len(str(k)) + len(str(v[0])) for k, v in self.cache.items()) / 1024
        }

