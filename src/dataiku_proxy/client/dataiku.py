import httpx
from typing import Dict, Any, AsyncGenerator, Optional
from openai import OpenAI, AsyncOpenAI
from ..core.config import settings


class DataikuClient:
    """Client for interacting with Dataiku's OpenAI-compatible LLM Mesh API"""
    
    def __init__(self):
        self.base_url = settings.dataiku_openai_base_url
        self.api_key = settings.dataiku_api_key
        
        # Initialize both sync and async clients
        self.sync_client = OpenAI(
            base_url=self.base_url,
            api_key=self.api_key
        )
        
        self.async_client = AsyncOpenAI(
            base_url=self.base_url,
            api_key=self.api_key
        )
    
    def create_completion(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a non-streaming completion using sync client"""
        try:
            response = self.sync_client.chat.completions.create(**request_data)
            return response.model_dump()
        except Exception as e:
            raise Exception(f"Dataiku API error: {str(e)}")
    
    async def create_completion_async(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a non-streaming completion using async client"""
        try:
            response = await self.async_client.chat.completions.create(**request_data)
            return response.model_dump()
        except Exception as e:
            raise Exception(f"Dataiku API error: {str(e)}")
    
    async def create_streaming_completion(
        self, 
        request_data: Dict[str, Any]
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Create a streaming completion using async client"""
        try:
            stream = await self.async_client.chat.completions.create(
                **request_data,
                stream=True
            )
            
            async for chunk in stream:
                yield chunk.model_dump()
                
        except Exception as e:
            raise Exception(f"Dataiku streaming API error: {str(e)}")
    
    def test_connection(self) -> bool:
        """Test connection to Dataiku API"""
        try:
            # Try to make a simple request to test connectivity
            test_request = {
                "model": "test",  # This might fail but will test auth
                "messages": [{"role": "user", "content": "test"}],
                "max_tokens": 1
            }
            self.sync_client.chat.completions.create(**test_request)
            return True
        except Exception as e:
            # If we get an auth error vs model error, we can distinguish
            error_msg = str(e).lower()
            if "authentication" in error_msg or "api key" in error_msg or "unauthorized" in error_msg:
                return False
            # Other errors might be model-related but connection is OK
            return True
    
    async def get_available_models(self) -> Optional[Dict[str, Any]]:
        """Attempt to get available models from Dataiku"""
        try:
            # Note: This endpoint might not exist in Dataiku's OpenAI API
            # But we'll try for completeness
            response = await self.async_client.models.list()
            return response.model_dump() if response else None
        except Exception:
            # If models endpoint doesn't exist, that's OK
            return None