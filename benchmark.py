"""Performance benchmarking for Astra Agent Runtime."""
import asyncio
import time
import statistics
from typing import List
import httpx


BASE_URL = "http://localhost:8000"
WARMUP_REQUESTS = 10
BENCHMARK_REQUESTS = 100


async def benchmark_endpoint(endpoint: str, method: str = "GET", json_data: dict = None) -> float:
    """Benchmark a single request."""
    async with httpx.AsyncClient() as client:
        start = time.time()
        
        if method == "GET":
            response = await client.get(f"{BASE_URL}{endpoint}")
        else:
            response = await client.post(f"{BASE_URL}{endpoint}", json=json_data, timeout=30.0)
        
        duration = time.time() - start
        
        if response.status_code not in [200, 201]:
            raise Exception(f"Request failed: {response.status_code}")
        
        return duration * 1000  # Convert to milliseconds


async def run_benchmark(name: str, endpoint: str, method: str = "GET", json_data: dict = None):
    """Run benchmark suite for an endpoint."""
    print(f"\n{'='*60}")
    print(f"Benchmarking: {name}")
    print(f"{'='*60}")
    
    # Warmup
    print(f"Warming up ({WARMUP_REQUESTS} requests)...")
    for _ in range(WARMUP_REQUESTS):
        try:
            await benchmark_endpoint(endpoint, method, json_data)
        except:
            pass
    
    # Actual benchmark
    print(f"Running benchmark ({BENCHMARK_REQUESTS} requests)...")
    latencies: List[float] = []
    failures = 0
    
    for i in range(BENCHMARK_REQUESTS):
        try:
            latency = await benchmark_endpoint(endpoint, method, json_data)
            latencies.append(latency)
        except Exception as e:
            failures += 1
            if failures <= 5:
                print(f"  Failed request {i+1}: {e}")
    
    if not latencies:
        print("❌ All requests failed!")
        return
    
    # Calculate statistics
    avg_latency = statistics.mean(latencies)
    median_latency = statistics.median(latencies)
    p95_latency = statistics.quantiles(latencies, n=20)[18]  # 95th percentile
    p99_latency = statistics.quantiles(latencies, n=100)[98]  # 99th percentile
    min_latency = min(latencies)
    max_latency = max(latencies)
    throughput = 1000 / avg_latency  # requests per second
    
    # Print results
    print(f"\n📊 Results:")
    print(f"  Total Requests:  {BENCHMARK_REQUESTS}")
    print(f"  Successful:      {len(latencies)} ({len(latencies)/BENCHMARK_REQUESTS*100:.1f}%)")
    print(f"  Failed:          {failures}")
    print(f"\n⏱️  Latency (ms):")
    print(f"  Average:         {avg_latency:.2f}")
    print(f"  Median:          {median_latency:.2f}")
    print(f"  Min:             {min_latency:.2f}")
    print(f"  Max:             {max_latency:.2f}")
    print(f"  P95:             {p95_latency:.2f}")
    print(f"  P99:             {p99_latency:.2f}")
    print(f"\n🚀 Throughput:")
    print(f"  {throughput:.2f} requests/second")


async def benchmark_concurrent_requests(name: str, endpoint: str, concurrent: int, json_data: dict = None):
    """Benchmark concurrent requests."""
    print(f"\n{'='*60}")
    print(f"Concurrent Benchmark: {name}")
    print(f"Concurrency: {concurrent}")
    print(f"{'='*60}")
    
    start_time = time.time()
    
    async def make_request():
        try:
            return await benchmark_endpoint(endpoint, "POST", json_data)
        except:
            return None
    
    # Execute concurrent requests
    tasks = [make_request() for _ in range(concurrent)]
    results = await asyncio.gather(*tasks)
    
    total_time = time.time() - start_time
    latencies = [r for r in results if r is not None]
    failures = concurrent - len(latencies)
    
    if not latencies:
        print("❌ All requests failed!")
        return
    
    avg_latency = statistics.mean(latencies)
    throughput = concurrent / total_time
    
    print(f"\n📊 Results:")
    print(f"  Total Requests:  {concurrent}")
    print(f"  Successful:      {len(latencies)} ({len(latencies)/concurrent*100:.1f}%)")
    print(f"  Failed:          {failures}")
    print(f"  Total Time:      {total_time:.2f}s")
    print(f"  Avg Latency:     {avg_latency:.2f}ms")
    print(f"  Throughput:      {throughput:.2f} requests/second")


async def main():
    """Run all benchmarks."""
    print("\n" + "="*60)
    print("🎯 Astra Agent Runtime - Performance Benchmark Suite")
    print("="*60)
    
    # Check if server is running
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{BASE_URL}/health")
            if response.status_code != 200:
                print("❌ Server not healthy!")
                return
    except:
        print("❌ Server not running. Start it with: python main.py")
        return
    
    print("✅ Server is running\n")
    
    # Benchmark health endpoint
    await run_benchmark(
        "Health Check",
        "/health",
        method="GET"
    )
    
    # Benchmark agent execution
    await run_benchmark(
        "LangGraph Agent Execution",
        "/api/agent/execute",
        method="POST",
        json_data={
            "task": "Benchmark performance test",
            "agent_type": "langgraph"
        }
    )
    
    # Benchmark memory operations
    await run_benchmark(
        "Memory Store Operation",
        "/api/memory/store",
        method="POST",
        json_data={
            "key": "benchmark_key",
            "value": {"test": "data"},
            "memory_type": "short_term"
        }
    )
    
    # Concurrent benchmark
    await benchmark_concurrent_requests(
        "Concurrent Agent Execution",
        "/api/agent/execute",
        concurrent=10,
        json_data={
            "task": "Concurrent benchmark test",
            "agent_type": "langgraph"
        }
    )
    
    print("\n" + "="*60)
    print("✅ Benchmark Suite Completed")
    print("="*60)


if __name__ == "__main__":
    asyncio.run(main())

