"""Pytest configuration and fixtures."""

import pytest
import asyncio
from typing import AsyncGenerator
from unittest.mock import MagicMock, AsyncMock

import httpx
from fastapi.testclient import TestClient

# Add src to path
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from dataiku_proxy.api.main import app
from dataiku_proxy.core.config import settings


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def test_client() -> TestClient:
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest.fixture
async def async_client() -> AsyncGenerator[httpx.AsyncClient, None]:
    """Create an async HTTP client for testing."""
    async with httpx.AsyncClient(app=app, base_url="http://testserver") as client:
        yield client


@pytest.fixture
def mock_dataiku_client():
    """Mock Dataiku client for testing."""
    mock = MagicMock()
    mock.create_completion_async = AsyncMock()
    mock.create_streaming_completion = AsyncMock()
    mock.test_connection = MagicMock(return_value=True)
    mock.get_available_models = AsyncMock(return_value=None)
    return mock


@pytest.fixture
def sample_anthropic_request():
    """Sample Anthropic API request for testing."""
    return {
        "model": "claude-3-5-sonnet-20241022",
        "max_tokens": 100,
        "messages": [
            {"role": "user", "content": "Hello, how are you?"}
        ]
    }


@pytest.fixture
def sample_openai_response():
    """Sample OpenAI API response for testing."""
    return {
        "id": "chatcmpl-test123",
        "object": "chat.completion",
        "created": 1234567890,
        "model": "test-model",
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": "Hello! I'm doing well, thank you for asking."
                },
                "finish_reason": "stop"
            }
        ],
        "usage": {
            "prompt_tokens": 10,
            "completion_tokens": 15,
            "total_tokens": 25
        }
    }


@pytest.fixture
def test_headers():
    """Test headers with API key."""
    return {
        "Content-Type": "application/json",
        "x-api-key": "dev-test-key"
    }