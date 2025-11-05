"""Agent orchestration with LangGraph and CrewAI integration."""
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum
import structlog

from src.resilience import retry_with_backoff, CircuitBreaker

logger = structlog.get_logger()


class AgentType(str, Enum):
    """Supported agent types."""
    LANGGRAPH = "langgraph"
    CREW = "crew"


class LangGraphAgent:
    """LangGraph workflow agent for dynamic task orchestration."""
    
    def __init__(self, agent_id: str, memory_manager, inference_optimizer):
        self.agent_id = agent_id
        self.memory = memory_manager
        self.inference = inference_optimizer
        self.circuit_breaker = CircuitBreaker(failure_threshold=3, recovery_timeout=30.0)
        
    @retry_with_backoff(max_retries=2, base_delay=0.5)
    async def execute_workflow(self, task: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Execute a LangGraph workflow with resilience patterns."""
        start_time = datetime.utcnow()
        
        try:
            logger.info("workflow_started", agent_id=self.agent_id, task=task[:50])
            
            # Step 1: Retrieve memory context
            memory_context = await self.memory.retrieve_long_term(self.agent_id, limit=3)
            
            # Step 2: Execute task with inference (with circuit breaker)
            prompt = f"Task: {task}\nContext: {context or {}}\nPrevious context: {memory_context}"
            result = await self.circuit_breaker.call(self.inference.generate, prompt)
            
            # Step 3: Store result in memory
            await self.memory.store_long_term(self.agent_id, {
                "task": task,
                "result": result,
                "timestamp": datetime.utcnow().isoformat()
            })
            
            duration = (datetime.utcnow() - start_time).total_seconds()
            logger.info("workflow_completed", agent_id=self.agent_id, duration_s=f"{duration:.3f}")
            
            return {
                "agent_id": self.agent_id,
                "status": "success",
                "result": result,
                "workflow": "langgraph",
                "execution_time_ms": duration * 1000
            }
            
        except Exception as e:
            duration = (datetime.utcnow() - start_time).total_seconds()
            logger.error("workflow_failed", agent_id=self.agent_id, error=str(e), duration_s=f"{duration:.3f}")
            
            return {
                "agent_id": self.agent_id,
                "status": "failed",
                "error": str(e),
                "error_type": type(e).__name__
            }


class CrewAIAgent:
    """CrewAI multi-agent coordination with parallel execution."""
    
    def __init__(self, crew_id: str, memory_manager, inference_optimizer):
        self.crew_id = crew_id
        self.memory = memory_manager
        self.inference = inference_optimizer
        self.circuit_breaker = CircuitBreaker(failure_threshold=3, recovery_timeout=30.0)
    
    @retry_with_backoff(max_retries=2, base_delay=0.5)
    async def execute_crew_task(self, task: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Execute a task with crew coordination - parallel agent execution."""
        start_time = datetime.utcnow()
        
        try:
            logger.info("crew_task_started", crew_id=self.crew_id, task=task[:50])
            
            # Create crew with specialized roles
            roles = ["researcher", "analyst", "synthesizer"]
            
            # Parallel execution of crew agents
            async def execute_role(role: str) -> tuple[str, str]:
                prompt = f"As a {role}, work on: {task}"
                result = await self.circuit_breaker.call(self.inference.generate, prompt)
                return role, result
            
            # Execute all roles in parallel
            results = await asyncio.gather(*[execute_role(role) for role in roles])
            crew_results = dict(results)
            
            # Synthesize results
            final_result = await self.circuit_breaker.call(
                self.inference.generate,
                f"Synthesize: {crew_results}"
            )
            
            # Store in memory
            await self.memory.store_long_term(self.crew_id, {
                "task": task,
                "final_result": final_result,
                "timestamp": datetime.utcnow().isoformat()
            })
            
            duration = (datetime.utcnow() - start_time).total_seconds()
            logger.info("crew_task_completed", crew_id=self.crew_id, duration_s=f"{duration:.3f}")
            
            return {
                "crew_id": self.crew_id,
                "status": "success",
                "crew_results": crew_results,
                "final_result": final_result,
                "agents_used": len(roles),
                "execution_time_ms": duration * 1000
            }
            
        except Exception as e:
            duration = (datetime.utcnow() - start_time).total_seconds()
            logger.error("crew_task_failed", crew_id=self.crew_id, error=str(e), duration_s=f"{duration:.3f}")
            
            return {
                "crew_id": self.crew_id,
                "status": "failed",
                "error": str(e),
                "error_type": type(e).__name__
            }


class AgentOrchestrator:
    """Orchestrates agent execution with dynamic task routing."""
    
    def __init__(self, memory_manager, inference_optimizer, telemetry_manager):
        self.memory = memory_manager
        self.inference = inference_optimizer
        self.telemetry = telemetry_manager
        self.task_queue = asyncio.Queue()
        
    async def execute_agent_task(self, task: str, agent_type: AgentType, 
                                 context: Optional[Dict] = None) -> Dict[str, Any]:
        """Execute a task with the specified agent type."""
        agent_id = f"{agent_type.value}_{int(datetime.utcnow().timestamp())}"
        
        async with self.telemetry.trace_operation("agent_execution"):
            if agent_type == AgentType.LANGGRAPH:
                agent = LangGraphAgent(agent_id, self.memory, self.inference)
                result = await agent.execute_workflow(task, context)
            elif agent_type == AgentType.CREW:
                agent = CrewAIAgent(agent_id, self.memory, self.inference)
                result = await agent.execute_crew_task(task, context)
            else:
                result = {"status": "error", "message": f"Unknown agent type: {agent_type}"}
            
            self.telemetry.record_agent_execution()
            return result

