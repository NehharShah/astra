"""Test suite for agent functionality."""
import pytest
from src.agents import LangGraphAgent, CrewAIAgent, AgentOrchestrator, AgentType


class TestLangGraphAgent:
    """Test LangGraph agent functionality."""
    
    @pytest.mark.asyncio
    async def test_langgraph_workflow_success(self, memory_manager, inference_optimizer):
        """Test successful workflow execution."""
        agent = LangGraphAgent("test_agent_1", memory_manager, inference_optimizer)
        
        result = await agent.execute_workflow("Test task for agent")
        
        assert result["status"] == "success"
        assert result["agent_id"] == "test_agent_1"
        assert "result" in result
        assert "execution_time_ms" in result
        assert result["workflow"] == "langgraph"
    
    @pytest.mark.asyncio
    async def test_langgraph_stores_memory(self, memory_manager, inference_optimizer):
        """Test that workflow results are stored in memory."""
        agent = LangGraphAgent("test_agent_2", memory_manager, inference_optimizer)
        
        await agent.execute_workflow("Store this task")
        
        memories = await memory_manager.retrieve_long_term("test_agent_2")
        assert len(memories) > 0
        assert memories[0]["content"]["task"] == "Store this task"
    
    @pytest.mark.asyncio
    async def test_langgraph_with_context(self, memory_manager, inference_optimizer):
        """Test workflow with additional context."""
        agent = LangGraphAgent("test_agent_3", memory_manager, inference_optimizer)
        
        context = {"priority": "high", "department": "engineering"}
        result = await agent.execute_workflow("Context test", context=context)
        
        assert result["status"] == "success"


class TestCrewAIAgent:
    """Test CrewAI multi-agent functionality."""
    
    @pytest.mark.asyncio
    async def test_crew_parallel_execution(self, memory_manager, inference_optimizer):
        """Test that crew agents execute in parallel."""
        agent = CrewAIAgent("test_crew_1", memory_manager, inference_optimizer)
        
        result = await agent.execute_crew_task("Research and analyze market trends")
        
        assert result["status"] == "success"
        assert result["agents_used"] == 3
        assert "crew_results" in result
        assert "researcher" in result["crew_results"]
        assert "analyst" in result["crew_results"]
        assert "synthesizer" in result["crew_results"]
    
    @pytest.mark.asyncio
    async def test_crew_stores_final_result(self, memory_manager, inference_optimizer):
        """Test that final synthesized result is stored."""
        agent = CrewAIAgent("test_crew_2", memory_manager, inference_optimizer)
        
        await agent.execute_crew_task("Analyze customer feedback")
        
        memories = await memory_manager.retrieve_long_term("test_crew_2")
        assert len(memories) > 0
        assert "final_result" in memories[0]["content"]


class TestAgentOrchestrator:
    """Test agent orchestration."""
    
    @pytest.mark.asyncio
    async def test_orchestrator_langgraph_execution(self, memory_manager, inference_optimizer, telemetry_manager):
        """Test orchestrator with LangGraph agent."""
        orchestrator = AgentOrchestrator(memory_manager, inference_optimizer, telemetry_manager)
        
        result = await orchestrator.execute_agent_task(
            "Test orchestration",
            AgentType.LANGGRAPH
        )
        
        assert result["status"] == "success"
        assert result["workflow"] == "langgraph"
    
    @pytest.mark.asyncio
    async def test_orchestrator_crew_execution(self, memory_manager, inference_optimizer, telemetry_manager):
        """Test orchestrator with CrewAI agent."""
        orchestrator = AgentOrchestrator(memory_manager, inference_optimizer, telemetry_manager)
        
        result = await orchestrator.execute_agent_task(
            "Test crew orchestration",
            AgentType.CREW
        )
        
        assert result["status"] == "success"
        assert result["agents_used"] == 3

