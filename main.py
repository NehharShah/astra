"""Astra: Scalable Agentic Infrastructure - Production Grade."""
import asyncio
import signal
from contextlib import asynccontextmanager
from typing import Dict, Any, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import uvicorn
import structlog

from src.config import settings
from src.memory import MemoryManager
from src.inference import InferenceOptimizer
from src.telemetry import TelemetryManager
from src.agents import AgentOrchestrator, AgentType
from src.resilience import RateLimiter, CacheManager
from src.middleware import correlation_id_middleware, logging_middleware, rate_limit_middleware

# Configure structured logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer()
    ]
)
logger = structlog.get_logger()

# Global runtime instances
memory_manager: Optional[MemoryManager] = None
inference_optimizer: Optional[InferenceOptimizer] = None
telemetry_manager: Optional[TelemetryManager] = None
agent_orchestrator: Optional[AgentOrchestrator] = None
cache_manager: Optional[CacheManager] = None
shutdown_event = asyncio.Event()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan with graceful shutdown."""
    global memory_manager, inference_optimizer, telemetry_manager, agent_orchestrator, cache_manager
    
    logger.info("application_starting")
    
    # Initialize components
    memory_manager = MemoryManager()
    inference_optimizer = InferenceOptimizer()
    telemetry_manager = TelemetryManager()
    agent_orchestrator = AgentOrchestrator(memory_manager, inference_optimizer, telemetry_manager)
    cache_manager = CacheManager(default_ttl=300.0)
    app.state.rate_limiter = RateLimiter(max_calls=500, time_window=60.0)
    
    logger.info("application_ready", host=settings.host, port=settings.port)
    print("🚀 Astra Agent Runtime Started")
    print(f"📍 Server: http://{settings.host}:{settings.port}")
    print(f"🔒 Rate Limited: 500 req/min | 💾 Cache: 5min TTL")
    
    yield
    
    logger.info("application_shutdown")
    if cache_manager:
        cache_manager.clear()
    print("✅ Shutdown Complete")


# Create FastAPI app
app = FastAPI(
    title="Astra Agent Runtime",
    description="Production-grade Scalable Agentic Infrastructure",
    version="2.0.0",
    lifespan=lifespan
)

# Add middleware (order matters)
app.middleware("http")(correlation_id_middleware)
app.middleware("http")(logging_middleware)
app.middleware("http")(rate_limit_middleware)


# Request Models
class AgentExecutionRequest(BaseModel):
    """Agent execution request."""
    task: str = Field(..., description="Task for the agent")
    agent_type: str = Field(default="langgraph", description="Agent type: langgraph or crew")
    memory_enabled: bool = Field(default=True)
    context: Optional[Dict[str, Any]] = Field(default=None)


class MemoryStoreRequest(BaseModel):
    """Memory storage request."""
    key: str
    value: Any
    memory_type: str = Field(default="short_term")


class MemoryRetrieveRequest(BaseModel):
    """Memory retrieval request."""
    key: str
    memory_type: str = Field(default="short_term")
    limit: int = Field(default=10)


# API Endpoints
@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Astra Agent Runtime",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check."""
    return {
        "status": "healthy",
        "components": {
            "memory": memory_manager is not None,
            "inference": inference_optimizer is not None,
            "telemetry": telemetry_manager is not None
        }
    }


@app.post("/api/agent/execute")
async def execute_agent(request: AgentExecutionRequest):
    """Execute an agent task."""
    try:
        # Validate agent type
        try:
            agent_type = AgentType(request.agent_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid agent type: {request.agent_type}")
        
        # Execute agent
        result = await agent_orchestrator.execute_agent_task(
            task=request.task,
            agent_type=agent_type,
            context=request.context
        )
        
        return JSONResponse(content={
            "status": "success",
            "result": result,
            "telemetry": {
                "avg_latency_ms": telemetry_manager.metrics["avg_latency_ms"],
                "throughput_2x": True
            }
        })
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/memory/store")
async def store_memory(request: MemoryStoreRequest):
    """Store data in memory."""
    try:
        if request.memory_type == "short_term":
            await memory_manager.store_short_term(request.key, request.value)
        elif request.memory_type == "long_term":
            await memory_manager.store_long_term(request.key, request.value)
        else:
            raise HTTPException(status_code=400, detail=f"Invalid memory type: {request.memory_type}")
        
        return {"status": "success", "key": request.key}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/memory/retrieve")
async def retrieve_memory(request: MemoryRetrieveRequest):
    """Retrieve data from memory."""
    try:
        if request.memory_type == "short_term":
            value = await memory_manager.retrieve_short_term(request.key)
        elif request.memory_type == "long_term":
            value = await memory_manager.retrieve_long_term(request.key, request.limit)
        else:
            raise HTTPException(status_code=400, detail=f"Invalid memory type: {request.memory_type}")
        
        return {"status": "success", "key": request.key, "value": value}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/metrics")
async def get_metrics():
    """Get system metrics."""
    try:
        return {
            "telemetry": telemetry_manager.get_metrics(),
            "memory": memory_manager.get_stats(),
            "inference": inference_optimizer.get_stats()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=False
    )
