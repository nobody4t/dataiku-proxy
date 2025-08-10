"""
MCP (Model Context Protocol) support for the Dataiku-Anthropic proxy.
This module handles tool calling and MCP-specific functionality.
"""
import json
from typing import Dict, List, Any, Optional, Union


class MCPHandler:
    """Handles Model Context Protocol (MCP) tool calling functionality"""
    
    @staticmethod
    def validate_anthropic_tools(tools: List[Dict[str, Any]]) -> bool:
        """Validate Anthropic tool format"""
        for tool in tools:
            if not isinstance(tool, dict):
                return False
            
            # Check required fields
            required_fields = ["name", "description", "input_schema"]
            if not all(field in tool for field in required_fields):
                return False
            
            # Validate input_schema
            schema = tool["input_schema"]
            if not isinstance(schema, dict) or "type" not in schema:
                return False
                
        return True
    
    @staticmethod
    def anthropic_tools_to_openai(anthropic_tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Convert Anthropic tools format to OpenAI functions format"""
        openai_tools = []
        
        for tool in anthropic_tools:
            openai_tool = {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool["description"],
                    "parameters": tool["input_schema"]
                }
            }
            openai_tools.append(openai_tool)
        
        return openai_tools
    
    @staticmethod
    def openai_tool_calls_to_anthropic(tool_calls: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Convert OpenAI tool calls to Anthropic tool_use format"""
        anthropic_content = []
        
        for tool_call in tool_calls:
            if tool_call.get("type") == "function":
                func = tool_call.get("function", {})
                
                # Parse arguments
                try:
                    arguments = json.loads(func.get("arguments", "{}"))
                except json.JSONDecodeError:
                    arguments = {}
                
                anthropic_content.append({
                    "type": "tool_use",
                    "id": tool_call.get("id"),
                    "name": func.get("name"),
                    "input": arguments
                })
        
        return anthropic_content
    
    @staticmethod
    def handle_tool_choice_conversion(anthropic_choice: Union[str, Dict[str, Any]]) -> Union[str, Dict[str, Any]]:
        """Convert Anthropic tool_choice to OpenAI format"""
        if isinstance(anthropic_choice, str):
            # Map string values
            choice_mapping = {
                "auto": "auto",
                "any": "required",  # OpenAI uses "required" for forcing tool use
                "none": "none"
            }
            return choice_mapping.get(anthropic_choice, anthropic_choice)
        
        elif isinstance(anthropic_choice, dict):
            # Handle specific tool choice
            if anthropic_choice.get("type") == "tool":
                return {
                    "type": "function",
                    "function": {
                        "name": anthropic_choice.get("name")
                    }
                }
        
        return anthropic_choice
    
    @staticmethod
    def create_tool_result_message(tool_call_id: str, result: Any) -> Dict[str, Any]:
        """Create a tool result message in Anthropic format"""
        return {
            "type": "tool_result",
            "tool_use_id": tool_call_id,
            "content": str(result) if not isinstance(result, str) else result
        }
    
    @staticmethod
    def extract_tool_calls_from_content(content: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract tool calls from Anthropic message content"""
        tool_calls = []
        
        for block in content:
            if block.get("type") == "tool_use":
                # Convert to OpenAI tool call format
                tool_calls.append({
                    "id": block.get("id"),
                    "type": "function",
                    "function": {
                        "name": block.get("name"),
                        "arguments": json.dumps(block.get("input", {}))
                    }
                })
        
        return tool_calls
    
    @staticmethod
    def process_tool_results(messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process tool results in message history for OpenAI format"""
        processed_messages = []
        
        for message in messages:
            if message.get("role") == "user" and isinstance(message.get("content"), list):
                # Check if this message contains tool results
                text_content = ""
                tool_results = []
                
                for block in message["content"]:
                    if block.get("type") == "text":
                        text_content += block.get("text", "")
                    elif block.get("type") == "tool_result":
                        tool_results.append(block)
                
                if tool_results:
                    # Convert tool results to OpenAI format
                    for result in tool_results:
                        processed_messages.append({
                            "role": "tool",
                            "tool_call_id": result.get("tool_use_id"),
                            "content": result.get("content", "")
                        })
                
                if text_content.strip():
                    processed_messages.append({
                        "role": "user",
                        "content": text_content
                    })
            else:
                # Regular message, pass through
                processed_messages.append(message)
        
        return processed_messages


class MCPToolRegistry:
    """Registry for managing MCP tools and their metadata"""
    
    def __init__(self):
        self.tools: Dict[str, Dict[str, Any]] = {}
    
    def register_tool(
        self, 
        name: str, 
        description: str, 
        input_schema: Dict[str, Any],
        handler: Optional[callable] = None
    ):
        """Register a tool in the registry"""
        self.tools[name] = {
            "name": name,
            "description": description,
            "input_schema": input_schema,
            "handler": handler
        }
    
    def get_tool(self, name: str) -> Optional[Dict[str, Any]]:
        """Get tool definition by name"""
        return self.tools.get(name)
    
    def list_tools(self) -> List[Dict[str, Any]]:
        """List all registered tools in Anthropic format"""
        return [
            {
                "name": tool["name"],
                "description": tool["description"],
                "input_schema": tool["input_schema"]
            }
            for tool in self.tools.values()
        ]
    
    def execute_tool(self, name: str, input_data: Dict[str, Any]) -> Any:
        """Execute a tool if it has a handler"""
        tool = self.tools.get(name)
        if not tool or not tool.get("handler"):
            raise ValueError(f"Tool '{name}' not found or has no handler")
        
        return tool["handler"](input_data)


# Global tool registry instance
tool_registry = MCPToolRegistry()


def setup_default_tools():
    """Set up default MCP tools"""
    
    # Example: Echo tool
    tool_registry.register_tool(
        name="echo",
        description="Echo back the input text",
        input_schema={
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Text to echo back"
                }
            },
            "required": ["text"]
        },
        handler=lambda input_data: f"Echo: {input_data.get('text', '')}"
    )
    
    # Example: Calculator tool
    tool_registry.register_tool(
        name="calculator",
        description="Perform basic arithmetic calculations",
        input_schema={
            "type": "object", 
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Mathematical expression to evaluate (e.g., '2 + 3 * 4')"
                }
            },
            "required": ["expression"]
        },
        handler=lambda input_data: _safe_eval(input_data.get("expression", ""))
    )


def _safe_eval(expression: str) -> str:
    """Safely evaluate mathematical expressions"""
    try:
        # Only allow basic mathematical operations
        allowed_names = {
            k: v for k, v in __builtins__.items()
            if k in ("abs", "round", "min", "max", "sum")
        }
        allowed_names.update({
            "__builtins__": {},
            "pow": pow
        })
        
        # Remove any potentially dangerous characters/functions
        if any(char in expression for char in ["import", "exec", "eval", "__"]):
            return "Error: Invalid expression"
        
        result = eval(expression, {"__builtins__": {}}, allowed_names)
        return str(result)
    except Exception as e:
        return f"Error: {str(e)}"


# Initialize default tools
setup_default_tools()