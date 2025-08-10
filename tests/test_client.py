"""
Test client for the Dataiku-Anthropic proxy
"""
import asyncio
import json
import httpx
import sys
import os
from typing import Dict, Any, AsyncGenerator

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))


class ProxyTestClient:
    """Test client for the proxy API"""
    
    def __init__(self, base_url: str = "http://localhost:8000", api_key: str = "dev-test-key"):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.headers = {
            "Content-Type": "application/json",
            "x-api-key": api_key
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Test health endpoint"""
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{self.base_url}/health")
            return response.json()
    
    async def list_models(self) -> Dict[str, Any]:
        """Test models endpoint"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/v1/models", 
                headers=self.headers
            )
            return response.json()
    
    async def list_tools(self) -> Dict[str, Any]:
        """Test tools endpoint"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/v1/tools", 
                headers=self.headers
            )
            return response.json()
    
    async def send_message(
        self, 
        message: str, 
        model: str = "claude-3-5-sonnet-20241022",
        stream: bool = False,
        tools: list = None
    ) -> Dict[str, Any]:
        """Test messages endpoint"""
        
        request_data = {
            "model": model,
            "max_tokens": 1000,
            "messages": [
                {"role": "user", "content": message}
            ],
            "stream": stream
        }
        
        if tools:
            request_data["tools"] = tools
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.base_url}/v1/messages",
                headers=self.headers,
                json=request_data
            )
            
            if stream:
                return {"stream": True, "response": response.text}
            else:
                return response.json()
    
    async def send_streaming_message(
        self, 
        message: str, 
        model: str = "claude-3-5-sonnet-20241022"
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Test streaming messages"""
        
        request_data = {
            "model": model,
            "max_tokens": 1000,
            "messages": [
                {"role": "user", "content": message}
            ],
            "stream": True
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/v1/messages",
                headers=self.headers,
                json=request_data
            ) as response:
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        try:
                            data = json.loads(line[6:])
                            yield data
                        except json.JSONDecodeError:
                            continue
    
    async def test_tool_calling(self) -> Dict[str, Any]:
        """Test tool calling functionality"""
        
        tools = [
            {
                "name": "calculator",
                "description": "Perform basic arithmetic calculations",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "expression": {
                            "type": "string",
                            "description": "Mathematical expression to evaluate"
                        }
                    },
                    "required": ["expression"]
                }
            }
        ]
        
        return await self.send_message(
            "What is 25 * 4 + 10?",
            tools=tools
        )


async def run_tests():
    """Run all tests"""
    print("🧪 Testing Dataiku-Anthropic Proxy...")
    
    client = ProxyTestClient()
    
    # Test 1: Health check
    print("\n1. Testing health endpoint...")
    try:
        health = await client.health_check()
        print(f"✅ Health: {health.get('status', 'unknown')}")
        if health.get('status') != 'healthy':
            print("⚠️  Proxy is not healthy - some tests may fail")
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return
    
    # Test 2: List models
    print("\n2. Testing models endpoint...")
    try:
        models = await client.list_models()
        print(f"✅ Found {len(models.get('data', []))} models")
    except Exception as e:
        print(f"❌ Models test failed: {e}")
    
    # Test 3: List tools
    print("\n3. Testing tools endpoint...")
    try:
        tools = await client.list_tools()
        print(f"✅ Found {tools.get('count', 0)} MCP tools")
    except Exception as e:
        print(f"❌ Tools test failed: {e}")
    
    # Test 4: Simple message
    print("\n4. Testing simple message...")
    try:
        response = await client.send_message("Hello, how are you?")
        if response.get("content"):
            print("✅ Simple message successful")
            print(f"   Response preview: {response['content'][0].get('text', '')[:100]}...")
        else:
            print(f"⚠️  Unexpected response format: {response}")
    except Exception as e:
        print(f"❌ Simple message failed: {e}")
    
    # Test 5: Streaming message
    print("\n5. Testing streaming message...")
    try:
        stream_count = 0
        async for chunk in client.send_streaming_message("Tell me a short joke"):
            stream_count += 1
            if stream_count > 5:  # Limit output
                break
        
        if stream_count > 0:
            print(f"✅ Streaming successful ({stream_count} chunks received)")
        else:
            print("⚠️  No streaming chunks received")
            
    except Exception as e:
        print(f"❌ Streaming test failed: {e}")
    
    # Test 6: Tool calling
    print("\n6. Testing tool calling...")
    try:
        response = await client.test_tool_calling()
        if response.get("content"):
            has_tool_use = any(
                block.get("type") == "tool_use" 
                for block in response["content"]
            )
            if has_tool_use:
                print("✅ Tool calling successful")
            else:
                print("⚠️  No tool use detected in response")
        else:
            print(f"⚠️  Unexpected response format: {response}")
    except Exception as e:
        print(f"❌ Tool calling test failed: {e}")
    
    print("\n🎉 Test suite completed!")


if __name__ == "__main__":
    asyncio.run(run_tests())