from typing import List, Dict, Any, Optional, Union, Literal
from pydantic import BaseModel, Field


# Anthropic API Request Models
class AnthropicMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: Union[str, List[Dict[str, Any]]]


class AnthropicTool(BaseModel):
    name: str
    description: str
    input_schema: Dict[str, Any]


class AnthropicRequest(BaseModel):
    model: str
    max_tokens: int
    messages: List[AnthropicMessage]
    system: Optional[str] = None
    temperature: Optional[float] = None
    top_p: Optional[float] = None
    top_k: Optional[int] = None
    stop_sequences: Optional[List[str]] = None
    stream: Optional[bool] = False
    tools: Optional[List[AnthropicTool]] = None
    tool_choice: Optional[Union[str, Dict[str, Any]]] = None


# Anthropic API Response Models
class AnthropicUsage(BaseModel):
    input_tokens: int
    output_tokens: int


class AnthropicContent(BaseModel):
    type: str
    text: Optional[str] = None
    # Tool use content fields
    id: Optional[str] = None
    name: Optional[str] = None
    input: Optional[Dict[str, Any]] = None


class AnthropicResponse(BaseModel):
    id: str
    type: str = "message"
    role: str = "assistant"
    content: List[AnthropicContent]
    model: str
    stop_reason: Optional[str] = None
    stop_sequence: Optional[str] = None
    usage: AnthropicUsage


# Streaming Models
class AnthropicStreamEvent(BaseModel):
    type: str
    message: Optional[AnthropicResponse] = None
    content_block: Optional[AnthropicContent] = None
    delta: Optional[Dict[str, Any]] = None
    usage: Optional[AnthropicUsage] = None


# OpenAI Models (for Dataiku integration)
class OpenAIMessage(BaseModel):
    role: str
    content: Optional[str] = None
    name: Optional[str] = None
    function_call: Optional[Dict[str, Any]] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    tool_call_id: Optional[str] = None


class OpenAIFunction(BaseModel):
    name: str
    description: str
    parameters: Dict[str, Any]


class OpenAITool(BaseModel):
    type: str = "function"
    function: OpenAIFunction


class OpenAIRequest(BaseModel):
    model: str
    messages: List[OpenAIMessage]
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None
    top_p: Optional[float] = None
    stop: Optional[Union[str, List[str]]] = None
    stream: Optional[bool] = False
    tools: Optional[List[OpenAITool]] = None
    tool_choice: Optional[Union[str, Dict[str, Any]]] = None