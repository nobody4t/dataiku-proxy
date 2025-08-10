import json
import uuid
from typing import Dict, List, Any, Optional, Union

from .models import (
    AnthropicRequest, AnthropicResponse, AnthropicMessage, AnthropicContent, 
    AnthropicUsage, AnthropicTool, OpenAIRequest, OpenAIMessage, 
    OpenAITool, OpenAIFunction
)
from .config import settings
from ..utils.mcp import MCPHandler


class FormatTranslator:
    """Translates between Anthropic and OpenAI API formats"""
    
    @staticmethod
    def anthropic_to_openai_request(anthropic_request: AnthropicRequest) -> OpenAIRequest:
        """Convert Anthropic request to OpenAI format for Dataiku"""
        
        # Translate model name
        model = settings.model_mapping.get(anthropic_request.model, anthropic_request.model)
        
        # Convert messages with MCP support
        openai_messages = []
        
        # Add system message if present
        if anthropic_request.system:
            openai_messages.append(OpenAIMessage(role="system", content=anthropic_request.system))
        
        # Process messages for tool results first
        processed_messages = MCPHandler.process_tool_results([msg.model_dump() for msg in anthropic_request.messages])
        
        # Convert processed messages to OpenAI format
        for msg_data in processed_messages:
            if msg_data.get("role") == "tool":
                # Tool result message
                openai_messages.append(OpenAIMessage(
                    role="tool",
                    content=msg_data.get("content"),
                    tool_call_id=msg_data.get("tool_call_id")
                ))
            else:
                # Regular message
                msg_content = msg_data.get("content")
                if isinstance(msg_content, str):
                    openai_messages.append(OpenAIMessage(role=msg_data["role"], content=msg_content))
                else:
                    # Handle complex content blocks (images, tools, etc.)
                    content_text = ""
                    tool_calls = []
                    
                    for content_block in msg_content:
                        if content_block.get("type") == "text":
                            content_text += content_block.get("text", "")
                        elif content_block.get("type") == "tool_use":
                            tool_calls.append({
                                "id": content_block.get("id"),
                                "type": "function",
                                "function": {
                                    "name": content_block.get("name"),
                                    "arguments": json.dumps(content_block.get("input", {}))
                                }
                            })
                    
                    openai_msg = OpenAIMessage(role=msg_data["role"])
                    if content_text:
                        openai_msg.content = content_text
                    if tool_calls and msg_data["role"] == "assistant":
                        openai_msg.tool_calls = tool_calls
                        
                    openai_messages.append(openai_msg)
        
        # Convert tools using MCP handler
        openai_tools = None
        if anthropic_request.tools:
            # Validate tools
            tools_list = [tool.model_dump() for tool in anthropic_request.tools]
            if MCPHandler.validate_anthropic_tools(tools_list):
                openai_tools = MCPHandler.anthropic_tools_to_openai(tools_list)
            else:
                raise ValueError("Invalid tool format in request")
        
        # Handle tool_choice using MCP handler
        tool_choice = None
        if anthropic_request.tool_choice:
            tool_choice = MCPHandler.handle_tool_choice_conversion(anthropic_request.tool_choice)
        
        # Handle stop sequences
        stop = None
        if anthropic_request.stop_sequences:
            stop = anthropic_request.stop_sequences
        
        return OpenAIRequest(
            model=model,
            messages=openai_messages,
            max_tokens=anthropic_request.max_tokens,
            temperature=anthropic_request.temperature,
            top_p=anthropic_request.top_p,
            stop=stop,
            stream=anthropic_request.stream,
            tools=openai_tools,
            tool_choice=tool_choice
        )
    
    @staticmethod
    def openai_to_anthropic_response(
        openai_response: Dict[str, Any], 
        original_model: str,
        request_id: Optional[str] = None
    ) -> AnthropicResponse:
        """Convert OpenAI response to Anthropic format"""
        
        if not request_id:
            request_id = str(uuid.uuid4())
        
        # Extract content from OpenAI response
        choice = openai_response.get("choices", [{}])[0]
        message = choice.get("message", {})
        content_blocks = []
        
        # Handle text content
        if message.get("content"):
            content_blocks.append(AnthropicContent(
                type="text",
                text=message["content"]
            ))
        
        # Handle tool calls using MCP handler
        if message.get("tool_calls"):
            tool_use_blocks = MCPHandler.openai_tool_calls_to_anthropic(message["tool_calls"])
            for block in tool_use_blocks:
                content_blocks.append(AnthropicContent(
                    type=block["type"],
                    id=block.get("id"),
                    name=block.get("name"),
                    input=block.get("input")
                ))
        
        # Handle usage
        usage_data = openai_response.get("usage", {})
        usage = AnthropicUsage(
            input_tokens=usage_data.get("prompt_tokens", 0),
            output_tokens=usage_data.get("completion_tokens", 0)
        )
        
        # Map stop reason
        finish_reason = choice.get("finish_reason")
        stop_reason = None
        if finish_reason == "stop":
            stop_reason = "end_turn"
        elif finish_reason == "length":
            stop_reason = "max_tokens"
        elif finish_reason == "tool_calls":
            stop_reason = "tool_use"
        elif finish_reason == "content_filter":
            stop_reason = "stop_sequence"
        
        return AnthropicResponse(
            id=request_id,
            type="message",
            role="assistant",
            content=content_blocks,
            model=original_model,
            stop_reason=stop_reason,
            usage=usage
        )
    
    @staticmethod
    def openai_stream_to_anthropic_event(
        chunk: Dict[str, Any], 
        original_model: str,
        request_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Convert OpenAI stream chunk to Anthropic stream event"""
        
        if not request_id:
            request_id = str(uuid.uuid4())
        
        choices = chunk.get("choices", [])
        if not choices:
            return None
        
        choice = choices[0]
        delta = choice.get("delta", {})
        finish_reason = choice.get("finish_reason")
        
        # Message start event
        if not hasattr(FormatTranslator, '_message_started'):
            FormatTranslator._message_started = True
            return {
                "type": "message_start",
                "message": {
                    "id": request_id,
                    "type": "message",
                    "role": "assistant",
                    "content": [],
                    "model": original_model,
                    "stop_reason": None,
                    "stop_sequence": None,
                    "usage": {"input_tokens": 0, "output_tokens": 0}
                }
            }
        
        # Content block start
        if delta.get("content") and not hasattr(FormatTranslator, '_content_started'):
            FormatTranslator._content_started = True
            return {
                "type": "content_block_start",
                "index": 0,
                "content_block": {
                    "type": "text",
                    "text": ""
                }
            }
        
        # Content block delta
        if delta.get("content"):
            return {
                "type": "content_block_delta",
                "index": 0,
                "delta": {
                    "type": "text_delta",
                    "text": delta["content"]
                }
            }
        
        # Tool calls handling
        if delta.get("tool_calls"):
            # Handle tool call streaming - simplified for now
            pass
        
        # Message end
        if finish_reason:
            FormatTranslator._message_started = False
            FormatTranslator._content_started = False
            
            stop_reason = None
            if finish_reason == "stop":
                stop_reason = "end_turn"
            elif finish_reason == "length":
                stop_reason = "max_tokens"
            elif finish_reason == "tool_calls":
                stop_reason = "tool_use"
            
            return {
                "type": "message_delta",
                "delta": {
                    "stop_reason": stop_reason,
                    "stop_sequence": None
                },
                "usage": {
                    "output_tokens": chunk.get("usage", {}).get("completion_tokens", 0)
                }
            }
        
        return None