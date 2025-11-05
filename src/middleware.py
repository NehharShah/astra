"""Production middleware: logging, correlation IDs, error handling."""
import time
import uuid
from typing import Callable
from fastapi import Request, Response
from fastapi.responses import JSONResponse
import structlog

logger = structlog.get_logger()


async def correlation_id_middleware(request: Request, call_next: Callable) -> Response:
    """Add correlation ID to all requests for distributed tracing."""
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    request.state.correlation_id = correlation_id
    
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = correlation_id
    
    return response


async def logging_middleware(request: Request, call_next: Callable) -> Response:
    """Structured logging for all requests."""
    start_time = time.time()
    correlation_id = getattr(request.state, "correlation_id", "unknown")
    
    logger.info(
        "request_started",
        method=request.method,
        path=request.url.path,
        correlation_id=correlation_id
    )
    
    try:
        response = await call_next(request)
        duration = time.time() - start_time
        
        logger.info(
            "request_completed",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=f"{duration * 1000:.2f}",
            correlation_id=correlation_id
        )
        
        return response
        
    except Exception as e:
        duration = time.time() - start_time
        
        logger.error(
            "request_failed",
            method=request.method,
            path=request.url.path,
            error=str(e),
            duration_ms=f"{duration * 1000:.2f}",
            correlation_id=correlation_id
        )
        
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal server error",
                "correlation_id": correlation_id,
                "message": str(e)
            }
        )


async def rate_limit_middleware(request: Request, call_next: Callable) -> Response:
    """Rate limiting middleware."""
    # Get rate limiter from app state
    rate_limiter = getattr(request.app.state, "rate_limiter", None)
    
    if rate_limiter and not await rate_limiter.acquire():
        retry_after = rate_limiter.get_retry_after()
        
        return JSONResponse(
            status_code=429,
            content={
                "error": "Too many requests",
                "retry_after": f"{retry_after:.2f}s"
            },
            headers={"Retry-After": str(int(retry_after) + 1)}
        )
    
    return await call_next(request)

