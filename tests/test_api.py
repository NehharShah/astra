"""Simple test script to verify Astra API functionality."""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import httpx
import json


def test_health():
    """Test health endpoint."""
    response = httpx.get("http://localhost:8000/health")
    print("Health Check:", response.json())
    assert response.status_code == 200


def test_langgraph_agent():
    """Test LangGraph agent execution."""
    response = httpx.post(
        "http://localhost:8000/api/agent/execute",
        json={
            "task": "Summarize the benefits of autonomous agents",
            "agent_type": "langgraph",
            "memory_enabled": True
        },
        timeout=30.0
    )
    result = response.json()
    print("\nLangGraph Agent Result:")
    print(json.dumps(result, indent=2))
    assert response.status_code == 200
    assert result["status"] == "success"


def test_crew_agent():
    """Test CrewAI agent execution."""
    response = httpx.post(
        "http://localhost:8000/api/agent/execute",
        json={
            "task": "Analyze market trends in AI infrastructure",
            "agent_type": "crew",
            "memory_enabled": True
        },
        timeout=30.0
    )
    result = response.json()
    print("\nCrewAI Agent Result:")
    print(json.dumps(result, indent=2))
    assert response.status_code == 200
    assert result["status"] == "success"


def test_metrics():
    """Test metrics endpoint."""
    response = httpx.get("http://localhost:8000/api/metrics")
    metrics = response.json()
    print("\nSystem Metrics:")
    print(json.dumps(metrics, indent=2))
    assert response.status_code == 200
    assert "telemetry" in metrics
    assert "inference" in metrics


def main():
    """Run all tests."""
    print("=" * 60)
    print("Testing Astra Agent Runtime")
    print("=" * 60)
    
    try:
        test_health()
        test_langgraph_agent()
        test_crew_agent()
        test_metrics()
        
        print("\n" + "=" * 60)
        print("✅ All tests passed!")
        print("=" * 60)
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        raise


if __name__ == "__main__":
    main()

