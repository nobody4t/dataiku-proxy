"""Tests for the API endpoints."""

import pytest
from unittest.mock import patch, AsyncMock


class TestHealthEndpoint:
    """Test the health check endpoint."""
    
    def test_health_endpoint_success(self, test_client):
        """Test health endpoint returns success."""
        response = test_client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "dataiku_connection" in data
    
    def test_health_endpoint_with_dataiku_failure(self, test_client):
        """Test health endpoint when Dataiku is unavailable."""
        with patch("dataiku_proxy.client.dataiku.DataikuClient.test_connection", return_value=False):
            response = test_client.get("/health")
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "unhealthy"
            assert data["dataiku_connection"] is False


class TestRootEndpoint:
    """Test the root endpoint."""
    
    def test_root_endpoint(self, test_client):
        """Test root endpoint returns basic info."""
        response = test_client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
        assert "endpoints" in data


class TestModelsEndpoint:
    """Test the models listing endpoint."""
    
    def test_models_endpoint_requires_auth(self, test_client):
        """Test models endpoint requires authentication."""
        response = test_client.get("/v1/models")
        assert response.status_code == 422  # Missing required header
    
    def test_models_endpoint_with_auth(self, test_client, test_headers):
        """Test models endpoint with authentication."""
        response = test_client.get("/v1/models", headers=test_headers)
        assert response.status_code == 200
        data = response.json()
        assert "data" in data


class TestToolsEndpoint:
    """Test the tools listing endpoint."""
    
    def test_tools_endpoint_requires_auth(self, test_client):
        """Test tools endpoint requires authentication."""
        response = test_client.get("/v1/tools")
        assert response.status_code == 422  # Missing required header
    
    def test_tools_endpoint_with_auth(self, test_client, test_headers):
        """Test tools endpoint with authentication."""
        response = test_client.get("/v1/tools", headers=test_headers)
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "count" in data


class TestMessagesEndpoint:
    """Test the main messages endpoint."""
    
    def test_messages_endpoint_requires_auth(self, test_client, sample_anthropic_request):
        """Test messages endpoint requires authentication."""
        response = test_client.post("/v1/messages", json=sample_anthropic_request)
        assert response.status_code == 422  # Missing required header
    
    @patch("dataiku_proxy.client.dataiku.DataikuClient.create_completion_async")
    def test_messages_endpoint_success(self, mock_create_completion, test_client, test_headers, 
                                     sample_anthropic_request, sample_openai_response):
        """Test successful message completion."""
        # Mock the Dataiku client response
        mock_create_completion.return_value = sample_openai_response
        
        response = test_client.post("/v1/messages", 
                                  json=sample_anthropic_request, 
                                  headers=test_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "content" in data
        assert "usage" in data
        assert data["role"] == "assistant"
    
    def test_messages_endpoint_validation_error(self, test_client, test_headers):
        """Test messages endpoint with invalid request."""
        invalid_request = {
            "model": "claude-3-5-sonnet-20241022",
            # Missing required fields
        }
        
        response = test_client.post("/v1/messages", 
                                  json=invalid_request, 
                                  headers=test_headers)
        
        assert response.status_code == 422
    
    @patch("dataiku_proxy.client.dataiku.DataikuClient.create_completion_async")
    def test_messages_endpoint_with_tools(self, mock_create_completion, test_client, 
                                        test_headers, sample_openai_response):
        """Test messages endpoint with tool calling."""
        request_with_tools = {
            "model": "claude-3-5-sonnet-20241022",
            "max_tokens": 100,
            "messages": [
                {"role": "user", "content": "What is 2+2?"}
            ],
            "tools": [
                {
                    "name": "calculator",
                    "description": "Perform calculations",
                    "input_schema": {
                        "type": "object",
                        "properties": {
                            "expression": {"type": "string"}
                        },
                        "required": ["expression"]
                    }
                }
            ]
        }
        
        # Mock response with tool call
        mock_openai_response = {
            **sample_openai_response,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [
                            {
                                "id": "call_123",
                                "type": "function",
                                "function": {
                                    "name": "calculator",
                                    "arguments": '{"expression": "2+2"}'
                                }
                            }
                        ]
                    },
                    "finish_reason": "tool_calls"
                }
            ]
        }
        
        mock_create_completion.return_value = mock_openai_response
        
        response = test_client.post("/v1/messages", 
                                  json=request_with_tools, 
                                  headers=test_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "content" in data
        # Should contain tool_use content
        tool_use_blocks = [block for block in data["content"] if block.get("type") == "tool_use"]
        assert len(tool_use_blocks) > 0