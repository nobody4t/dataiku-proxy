"""Tests for the format translator."""

import pytest
import json
from unittest.mock import patch

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from dataiku_proxy.core.translator import FormatTranslator
from dataiku_proxy.core.models import AnthropicRequest, AnthropicMessage


class TestFormatTranslator:
    """Test the format translation between Anthropic and OpenAI formats."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.translator = FormatTranslator()
    
    def test_simple_message_translation(self):
        """Test translating a simple message from Anthropic to OpenAI format."""
        anthropic_request = AnthropicRequest(
            model="claude-3-5-sonnet-20241022",
            max_tokens=100,
            messages=[
                AnthropicMessage(role="user", content="Hello, world!")
            ]
        )
        
        openai_request = self.translator.anthropic_to_openai_request(anthropic_request)
        
        assert openai_request.model in ["claude-3-5-sonnet-20241022", "mapped_model"]
        assert openai_request.max_tokens == 100
        assert len(openai_request.messages) == 1
        assert openai_request.messages[0].role == "user"
        assert openai_request.messages[0].content == "Hello, world!"
    
    def test_system_message_translation(self):
        """Test translating system message."""
        anthropic_request = AnthropicRequest(
            model="claude-3-5-sonnet-20241022",
            max_tokens=100,
            system="You are a helpful assistant.",
            messages=[
                AnthropicMessage(role="user", content="Hello!")
            ]
        )
        
        openai_request = self.translator.anthropic_to_openai_request(anthropic_request)
        
        # Should have system message first
        assert len(openai_request.messages) == 2
        assert openai_request.messages[0].role == "system"
        assert openai_request.messages[0].content == "You are a helpful assistant."
        assert openai_request.messages[1].role == "user"
        assert openai_request.messages[1].content == "Hello!"
    
    def test_tool_translation(self):
        """Test translating tools from Anthropic to OpenAI format."""
        anthropic_request = AnthropicRequest(
            model="claude-3-5-sonnet-20241022",
            max_tokens=100,
            messages=[
                AnthropicMessage(role="user", content="Calculate 2+2")
            ],
            tools=[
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
        )
        
        openai_request = self.translator.anthropic_to_openai_request(anthropic_request)
        
        assert openai_request.tools is not None
        assert len(openai_request.tools) == 1
        tool = openai_request.tools[0]
        assert tool["type"] == "function"
        assert tool["function"]["name"] == "calculator"
        assert tool["function"]["description"] == "Perform calculations"
        assert "properties" in tool["function"]["parameters"]
    
    def test_response_translation(self):
        """Test translating OpenAI response to Anthropic format."""
        openai_response = {
            "id": "chatcmpl-test123",
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "Hello! How can I help you today?"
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
        
        anthropic_response = self.translator.openai_to_anthropic_response(
            openai_response, "claude-3-5-sonnet-20241022", "msg_123"
        )
        
        assert anthropic_response.id == "msg_123"
        assert anthropic_response.model == "claude-3-5-sonnet-20241022"
        assert anthropic_response.role == "assistant"
        assert len(anthropic_response.content) == 1
        assert anthropic_response.content[0].type == "text"
        assert anthropic_response.content[0].text == "Hello! How can I help you today?"
        assert anthropic_response.usage.input_tokens == 10
        assert anthropic_response.usage.output_tokens == 15
        assert anthropic_response.stop_reason == "end_turn"
    
    def test_tool_call_response_translation(self):
        """Test translating OpenAI response with tool calls."""
        openai_response = {
            "id": "chatcmpl-test123",
            "choices": [
                {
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
            ],
            "usage": {
                "prompt_tokens": 20,
                "completion_tokens": 5,
                "total_tokens": 25
            }
        }
        
        anthropic_response = self.translator.openai_to_anthropic_response(
            openai_response, "claude-3-5-sonnet-20241022", "msg_123"
        )
        
        assert len(anthropic_response.content) == 1
        tool_use = anthropic_response.content[0]
        assert tool_use.type == "tool_use"
        assert tool_use.id == "call_123"
        assert tool_use.name == "calculator"
        assert tool_use.input == {"expression": "2+2"}
        assert anthropic_response.stop_reason == "tool_use"
    
    def test_streaming_translation(self):
        """Test streaming chunk translation."""
        # Reset streaming state
        if hasattr(FormatTranslator, '_message_started'):
            delattr(FormatTranslator, '_message_started')
        if hasattr(FormatTranslator, '_content_started'):
            delattr(FormatTranslator, '_content_started')
        
        # Test message start
        chunk = {
            "choices": [
                {
                    "delta": {},
                    "finish_reason": None
                }
            ]
        }
        
        event = self.translator.openai_stream_to_anthropic_event(
            chunk, "claude-3-5-sonnet-20241022", "msg_123"
        )
        
        assert event is not None
        assert event["type"] == "message_start"
        assert "message" in event
        assert event["message"]["id"] == "msg_123"
        
        # Test content delta
        chunk_with_content = {
            "choices": [
                {
                    "delta": {"content": "Hello"},
                    "finish_reason": None
                }
            ]
        }
        
        event = self.translator.openai_stream_to_anthropic_event(
            chunk_with_content, "claude-3-5-sonnet-20241022", "msg_123"
        )
        
        # Should get content_block_start first
        assert event["type"] == "content_block_start"
        
        # Next call should get content delta
        event = self.translator.openai_stream_to_anthropic_event(
            chunk_with_content, "claude-3-5-sonnet-20241022", "msg_123"
        )
        
        assert event["type"] == "content_block_delta"
        assert event["delta"]["text"] == "Hello"
    
    @patch("dataiku_proxy.core.config.settings.model_mapping", {"claude-3-5-sonnet-20241022": "dataiku-model-1"})
    def test_model_mapping(self):
        """Test model name mapping."""
        anthropic_request = AnthropicRequest(
            model="claude-3-5-sonnet-20241022",
            max_tokens=100,
            messages=[
                AnthropicMessage(role="user", content="Hello!")
            ]
        )
        
        openai_request = self.translator.anthropic_to_openai_request(anthropic_request)
        
        assert openai_request.model == "dataiku-model-1"