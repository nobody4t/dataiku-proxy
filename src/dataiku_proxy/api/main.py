import json
import uuid
from typing import Dict, Any

from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse
from contextlib import asynccontextmanager

from ..core.config import settings
from ..core.models import AnthropicRequest, AnthropicResponse
from ..core.translator import FormatTranslator
from ..client.dataiku import DataikuClient
from ..utils.auth import auth_manager, ErrorHandler, ConfigValidator
from ..utils.mcp import tool_registry

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("Starting Dataiku-Anthropic Proxy...")
    
    # Validate configuration
    config_validation = ConfigValidator.validate_dataiku_config()
    if not config_validation["valid"]:
        print("❌ Configuration validation failed:")
        for issue in config_validation["issues"]:
            print(f"  - {issue}")
        raise RuntimeError("Invalid configuration")
    
    if config_validation["warnings"]:
        print("⚠️  Configuration warnings:")
        for warning in config_validation["warnings"]:
            print(f"  - {warning}")
    
    print("✅ Configuration validated")
    print(f"🔗 Dataiku URL: {settings.dataiku_openai_base_url}")
    print(f"📋 Model mappings: {len(settings.model_mapping)}")
    print(f"🛠️  Available MCP tools: {len(tool_registry.list_tools())}")
    
    yield
    
    # Shutdown
    print("Shutting down proxy...")


app = FastAPI(
    title="Dataiku-Anthropic Proxy",
    description="Proxy that translates Anthropic API calls to Dataiku DSS LLM Mesh",
    version="1.0.0",
    lifespan=lifespan
)

# Global client instance
dataiku_client = DataikuClient()
translator = FormatTranslator()


async def verify_api_key(x_api_key: str = Header(...)):
    """Verify API key"""
    if not x_api_key:
        raise HTTPException(status_code=401, detail="Missing API key")
    
    # For development, allow any key that starts with "dev-" or "test-"
    if x_api_key.startswith(("dev-", "test-")):
        return x_api_key
    
    # In production, implement proper key validation
    key_info = auth_manager.verify_api_key(x_api_key)
    if not key_info:
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    return x_api_key


@app.get("/")
async def root():
    return {
        "message": "Dataiku-Anthropic Proxy Server", 
        "version": "1.0.0",
        "endpoints": ["/v1/messages"]
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        is_healthy = dataiku_client.test_connection()
        config_validation = ConfigValidator.validate_dataiku_config()
        
        return {
            "status": "healthy" if is_healthy and config_validation["valid"] else "unhealthy",
            "dataiku_connection": is_healthy,
            "dataiku_base_url": settings.dataiku_openai_base_url,
            "configuration": config_validation,
            "mcp_tools": len(tool_registry.list_tools())
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "dataiku_connection": False
        }


@app.post("/v1/messages")
async def create_message(
    request: AnthropicRequest,
    api_key: str = Depends(verify_api_key)
):
    """Main endpoint that mimics Anthropic's /v1/messages API"""
    try:
        # Generate request ID
        request_id = f"msg_{uuid.uuid4().hex[:12]}"
        
        # Translate Anthropic request to OpenAI format
        openai_request = translator.anthropic_to_openai_request(request)
        
        # Convert to dict for API call
        request_data = openai_request.model_dump(exclude_none=True)
        
        # Handle streaming vs non-streaming
        if request.stream:
            return await handle_streaming_request(request_data, request.model, request_id)
        else:
            return await handle_non_streaming_request(request_data, request.model, request_id)
    
    except ValueError as e:
        raise ErrorHandler.handle_translation_error(e)
    except Exception as e:
        raise ErrorHandler.handle_generic_error(e)


async def handle_non_streaming_request(
    request_data: Dict[str, Any], 
    original_model: str, 
    request_id: str
) -> AnthropicResponse:
    """Handle non-streaming requests"""
    try:
        # Call Dataiku API
        openai_response = await dataiku_client.create_completion_async(request_data)
        
        # Translate response back to Anthropic format
        anthropic_response = translator.openai_to_anthropic_response(
            openai_response, original_model, request_id
        )
        
        return anthropic_response
    
    except Exception as e:
        raise ErrorHandler.handle_dataiku_error(e)


async def handle_streaming_request(
    request_data: Dict[str, Any], 
    original_model: str, 
    request_id: str
) -> StreamingResponse:
    """Handle streaming requests"""
    
    async def generate_anthropic_stream():
        try:
            # Reset translator state for new stream
            if hasattr(FormatTranslator, '_message_started'):
                delattr(FormatTranslator, '_message_started')
            if hasattr(FormatTranslator, '_content_started'):
                delattr(FormatTranslator, '_content_started')
            
            async for chunk in dataiku_client.create_streaming_completion(request_data):
                # Translate OpenAI stream chunk to Anthropic event
                anthropic_event = translator.openai_stream_to_anthropic_event(
                    chunk, original_model, request_id
                )
                
                if anthropic_event:
                    # Format as SSE
                    yield f"event: {anthropic_event['type']}\n"
                    yield f"data: {json.dumps(anthropic_event)}\n\n"
            
            # Send final message_stop event
            yield "event: message_stop\n"
            yield "data: {}\n\n"
            
        except Exception as e:
            # Send error event
            error_event = {
                "type": "error",
                "error": {
                    "type": "api_error",
                    "message": str(e)
                }
            }
            yield f"event: error\n"
            yield f"data: {json.dumps(error_event)}\n\n"
    
    return StreamingResponse(
        generate_anthropic_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"  # Disable nginx buffering
        }
    )


@app.get("/v1/models")
async def list_models(api_key: str = Depends(verify_api_key)):
    """List available models (mapped from Dataiku)"""
    try:
        # Get models from Dataiku if available
        dataiku_models = await dataiku_client.get_available_models()
        
        # Return mapped models
        anthropic_models = []
        for anthropic_name, dataiku_id in settings.model_mapping.items():
            anthropic_models.append({
                "id": anthropic_name,
                "type": "model",
                "dataiku_llm_id": dataiku_id
            })
        
        return {
            "data": anthropic_models,
            "dataiku_models": dataiku_models
        }
    
    except Exception as e:
        raise ErrorHandler.handle_generic_error(e)


@app.get("/v1/tools")
async def list_tools(api_key: str = Depends(verify_api_key)):
    """List available MCP tools"""
    return {
        "data": tool_registry.list_tools(),
        "count": len(tool_registry.list_tools())
    }


@app.get("/config")
async def get_config(api_key: str = Depends(verify_api_key)):
    """Get current configuration (admin endpoint)"""
    config_validation = ConfigValidator.validate_dataiku_config()
    return {
        "validation": config_validation,
        "settings": {
            "proxy_host": settings.proxy_host,
            "proxy_port": settings.proxy_port,
            "model_mappings": settings.model_mapping
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.proxy_host,
        port=settings.proxy_port,
        reload=True
    )