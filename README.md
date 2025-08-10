# Dataiku DSS to Anthropic API Proxy

A FastAPI-based proxy server that translates Anthropic API calls to Dataiku DSS LLM Mesh, enabling you to use Dataiku's LLM models through an Anthropic-compatible interface.

## Features

- ✅ **Anthropic API Compatibility**: Full `/v1/messages` endpoint support
- ✅ **Streaming Support**: Real-time response streaming
- ✅ **Tool Calling**: MCP (Model Context Protocol) support
- ✅ **Authentication**: API key-based authentication
- ✅ **Error Handling**: Comprehensive error handling and validation
- ✅ **Health Monitoring**: Built-in health checks and configuration validation

## Quick Start

### Installation

```bash
# Install package
pip install -e .

# OR for development
make dev-setup
```

### Configuration

```bash
# Copy example configuration
cp .env.example .env

# Edit with your Dataiku DSS details
vim .env
```

### Run

```bash
# Using CLI
dataiku-proxy

# OR using make
make run

# OR for development with auto-reload
make run-dev
```

### Test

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

## Project Structure

```
dataiku-proxy/
├── src/dataiku_proxy/           # Main package
│   ├── api/                     # FastAPI application
│   ├── core/                    # Business logic
│   ├── client/                  # External integrations
│   └── utils/                   # Utilities
├── tests/                       # Test suite
├── scripts/                     # Utility scripts
├── docs/                        # Documentation
└── requirements.txt             # Dependencies
```

## Documentation

- **[User Guide](docs/README.md)** - Complete usage documentation
- **[Architecture](docs/ARCHITECTURE.md)** - Architecture decisions and design
- **[Development Guide](docs/DEVELOPMENT.md)** - Development setup and guidelines

## API Endpoints

- `POST /v1/messages` - Anthropic-compatible messages (streaming & non-streaming)
- `GET /v1/models` - List available models  
- `GET /v1/tools` - List MCP tools
- `GET /health` - Health check and diagnostics

## Development

```bash
# Setup development environment
make dev-setup

# Run with auto-reload
make run-dev

# Run tests
make test

# Format code
make format

# Run all checks
make check-all
```

## Requirements

- Python 3.8+
- Access to Dataiku DSS 13.2+ with LLM Mesh
- Valid DSS API key

## Architecture

```
Client (Anthropic API) → Proxy Server → Dataiku DSS (OpenAI-compatible API) → LLM Models
```

The proxy leverages Dataiku's built-in OpenAI-compatible LLM Mesh API, providing a thin translation layer between Anthropic and OpenAI formats.

## License

MIT License - see LICENSE file for details.

## Contributing

See [Development Guide](docs/DEVELOPMENT.md) for contribution guidelines.

## Support

- 📖 [Full Documentation](docs/README.md)
- 🏗️ [Architecture Guide](docs/ARCHITECTURE.md)
- 🛠️ [Development Setup](docs/DEVELOPMENT.md)
- 🐛 Issues: Create an issue in this repository