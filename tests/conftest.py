"""Pytest configuration and fixtures."""
import pytest
from src.memory import MemoryManager
from src.inference import InferenceOptimizer
from src.telemetry import TelemetryManager


@pytest.fixture
def memory_manager():
    """Create a memory manager for testing."""
    return MemoryManager()


@pytest.fixture
def inference_optimizer():
    """Create an inference optimizer for testing."""
    return InferenceOptimizer()


@pytest.fixture
def telemetry_manager():
    """Create a telemetry manager for testing."""
    return TelemetryManager()

