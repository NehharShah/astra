"""Simple demo of Astra Agent Runtime."""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import httpx
import json


BASE_URL = "http://localhost:8000"


def test_langgraph_agent():
    """Test LangGraph agent."""
    print("\n🔹 Testing LangGraph Agent...")
    response = httpx.post(
        f"{BASE_URL}/api/agent/execute",
        json={
            "task": "Analyze the benefits of autonomous agent systems",
            "agent_type": "langgraph"
        },
        timeout=30.0
    )
    result = response.json()
    print(f"✅ Status: {result['status']}")
    print(f"📊 Latency: {result['telemetry']['avg_latency_ms']:.2f}ms")
    print(f"⚡ 2x Throughput: {result['telemetry']['throughput_2x']}")
    return result


def test_crew_agent():
    """Test CrewAI multi-agent."""
    print("\n🔹 Testing CrewAI Multi-Agent...")
    response = httpx.post(
        f"{BASE_URL}/api/agent/execute",
        json={
            "task": "Research AI infrastructure trends and synthesize insights",
            "agent_type": "crew"
        },
        timeout=30.0
    )
    result = response.json()
    print(f"✅ Status: {result['status']}")
    print(f"👥 Agents Used: {result['result'].get('agents_used', 'N/A')}")
    return result


def test_memory():
    """Test memory operations."""
    print("\n🔹 Testing Memory System...")
    
    # Store memory
    httpx.post(f"{BASE_URL}/api/memory/store", json={
        "key": "demo_session",
        "value": {"user": "demo", "timestamp": "2025"},
        "memory_type": "short_term"
    })
    print("✅ Memory stored")
    
    # Retrieve memory
    response = httpx.post(f"{BASE_URL}/api/memory/retrieve", json={
        "key": "demo_session",
        "memory_type": "short_term"
    })
    print(f"✅ Memory retrieved: {response.json()['value']}")


def get_metrics():
    """Get system metrics."""
    print("\n🔹 System Metrics...")
    response = httpx.get(f"{BASE_URL}/api/metrics")
    metrics = response.json()
    
    print(f"📊 Total Requests: {metrics['telemetry']['requests_total']}")
    print(f"📊 Agent Executions: {metrics['telemetry']['agent_executions']}")
    print(f"📊 Avg Latency: {metrics['telemetry']['avg_latency_ms']:.2f}ms")
    print(f"📊 Throughput Improvement: {metrics['telemetry']['throughput_improvement']}")
    print(f"💾 Memory Entries: {metrics['memory']['total_entries']}")


def main():
    """Run demo."""
    print("=" * 60)
    print("🚀 Astra Agent Runtime - Demo")
    print("=" * 60)
    
    try:
        # Check health
        response = httpx.get(f"{BASE_URL}/health")
        if response.status_code != 200:
            print("❌ Server not running. Start it with: python main.py")
            return
        
        print("✅ Server is healthy\n")
        
        # Run tests
        test_langgraph_agent()
        test_crew_agent()
        test_memory()
        get_metrics()
        
        print("\n" + "=" * 60)
        print("✅ Demo completed successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("Make sure the server is running: python main.py")


if __name__ == "__main__":
    main()

