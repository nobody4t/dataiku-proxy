# Dataiku DSS to Anthropic API Proxy

A FastAPI-based proxy server that translates Anthropic API calls to Dataiku DSS LLM Mesh, enabling you to use Dataiku's LLM models through an Anthropic-compatible interface.

## Features

- ✅ **Anthropic API Compatibility**: Full `/v1/messages` endpoint support
- ✅ **Streaming Support**: Real-time response streaming
- ✅ **Tool Calling**: MCP (Model Context Protocol) support
- ✅ **Authentication**: API key-based authentication
- ✅ **Error Handling**: Comprehensive error handling and validation
- ✅ **Health Monitoring**: Built-in health checks and configuration validation

## Architecture

```
Client (Anthropic API) → Proxy Server → Dataiku DSS (OpenAI-compatible API) → LLM Models
```

The proxy translates between:
- **Anthropic format** ↔ **OpenAI format** (used by Dataiku LLM Mesh)
- **Authentication**: `x-api-key` ↔ DSS API key
- **Streaming protocols**: Anthropic SSE ↔ OpenAI streaming chunks
- **Tool calling**: Anthropic tools ↔ OpenAI functions

## Quick Start

### 1. Configuration

Copy the example environment file:
```bash
cp .env.example .env
```

Edit `.env` with your Dataiku DSS settings:
```env
# Dataiku DSS Configuration
DATAIKU_BASE_URL=http://your-dss-server:8080
DATAIKU_PROJECT_KEY=YOUR_PROJECT_KEY
DATAIKU_API_KEY=YOUR_DSS_API_KEY

# Model Mapping (Anthropic model name -> Dataiku LLM ID)
MODEL_MAPPING='{"claude-3-5-sonnet-20241022": "your_dataiku_llm_id"}'
```

### 2. Installation

```bash
pip install -r requirements.txt
```

### 3. Run the Proxy

```bash
python main.py
```

The proxy will start on `http://localhost:8000` by default.

### 4. Test the Proxy

```bash
python test_client.py
```

## API Endpoints

### Messages API (Anthropic Compatible)
- `POST /v1/messages` - Send messages (streaming and non-streaming)
- `GET /v1/models` - List available models
- `GET /v1/tools` - List available MCP tools

### Admin Endpoints
- `GET /` - Server information
- `GET /health` - Health check and configuration status
- `GET /config` - Current configuration details

## Usage Examples

### Python Client

```python
import httpx

# Non-streaming request
response = httpx.post("http://localhost:8000/v1/messages", 
    headers={"x-api-key": "dev-test-key"},
    json={
        "model": "claude-3-5-sonnet-20241022",
        "max_tokens": 1000,
        "messages": [
            {"role": "user", "content": "Hello!"}
        ]
    }
)
```

### cURL

```bash
curl -X POST http://localhost:8000/v1/messages \
  -H "Content-Type: application/json" \
  -H "x-api-key: dev-test-key" \
  -d '{
    "model": "claude-3-5-sonnet-20241022",
    "max_tokens": 1000,
    "messages": [
      {"role": "user", "content": "Hello!"}
    ]
  }'
```

### Streaming

```bash
curl -X POST http://localhost:8000/v1/messages \
  -H "Content-Type: application/json" \
  -H "x-api-key: dev-test-key" \
  -d '{
    "model": "claude-3-5-sonnet-20241022",
    "max_tokens": 1000,
    "stream": true,
    "messages": [
      {"role": "user", "content": "Tell me a story"}
    ]
  }'
```

### Tool Calling

```bash
curl -X POST http://localhost:8000/v1/messages \
  -H "Content-Type: application/json" \
  -H "x-api-key: dev-test-key" \
  -d '{
    "model": "claude-3-5-sonnet-20241022",
    "max_tokens": 1000,
    "messages": [
      {"role": "user", "content": "What is 25 * 4?"}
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
  }'
```

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `DATAIKU_BASE_URL` | Dataiku DSS base URL | Yes |
| `DATAIKU_PROJECT_KEY` | DSS project key | Yes |
| `DATAIKU_API_KEY` | DSS API key | Yes |
| `MODEL_MAPPING` | JSON mapping of model names | No |
| `PROXY_HOST` | Proxy server host | No (default: 0.0.0.0) |
| `PROXY_PORT` | Proxy server port | No (default: 8000) |

### Model Mapping

Map Anthropic model names to your Dataiku LLM IDs:

```json
{
  "claude-3-5-sonnet-20241022": "my-dataiku-llm-1",
  "claude-3-haiku-20240307": "my-dataiku-llm-2"
}
```

## MCP Tool Support

The proxy includes built-in MCP tools:

- **Calculator**: Basic arithmetic operations
- **Echo**: Echo back input text

You can add custom tools by modifying `mcp_support.py`.

## Error Handling

The proxy provides detailed error messages for common issues:

- **401 Unauthorized**: Invalid or missing API key
- **404 Not Found**: Dataiku resource not found
- **503 Service Unavailable**: Cannot connect to Dataiku DSS
- **422 Validation Error**: Invalid request format
- **500 Internal Error**: General server errors

## Development

### Project Structure

```
dataiku-proxy/
├── main.py              # FastAPI application
├── config.py            # Configuration management
├── models.py            # Pydantic models
├── translator.py        # Format translation logic
├── dataiku_client.py    # Dataiku API client
├── auth.py              # Authentication & error handling
├── mcp_support.py       # MCP tool support
├── test_client.py       # Test client
├── requirements.txt     # Dependencies
├── .env.example         # Example configuration
└── README.md           # This file
```

### Running Tests

```bash
# Start the proxy
python main.py

# In another terminal, run tests
python test_client.py
```

### Adding Custom Tools

1. Edit `mcp_support.py`
2. Register your tool using `tool_registry.register_tool()`
3. Implement the tool handler function

## Troubleshooting

### Common Issues

1. **"Configuration validation failed"**
   - Check your `.env` file has all required variables
   - Verify Dataiku DSS URL is accessible

2. **"Dataiku authentication failed"**
   - Verify your DSS API key is valid
   - Check project permissions

3. **"Model not found"**
   - Update your `MODEL_MAPPING` with correct LLM IDs
   - Use `/v1/models` endpoint to see available models

### Health Check

Use the health endpoint to diagnose issues:

```bash
curl http://localhost:8000/health
```

This will show:
- Dataiku connection status
- Configuration validation
- Available MCP tools

## License

MIT License - see LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request