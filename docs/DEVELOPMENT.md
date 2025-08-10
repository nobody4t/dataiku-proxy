# Development Guide

This guide covers setting up the development environment and contributing to the Dataiku-Anthropic Proxy.

## Project Structure

```
dataiku-proxy/
├── src/dataiku_proxy/           # Main package source
│   ├── __init__.py             # Package initialization
│   ├── cli.py                  # Command-line interface
│   ├── api/                    # API layer
│   │   ├── __init__.py
│   │   └── main.py             # FastAPI application
│   ├── core/                   # Core business logic
│   │   ├── __init__.py
│   │   ├── config.py           # Configuration management
│   │   ├── models.py           # Pydantic models
│   │   └── translator.py       # Format translation
│   ├── client/                 # External integrations
│   │   ├── __init__.py
│   │   └── dataiku.py          # Dataiku client
│   └── utils/                  # Utilities and helpers
│       ├── __init__.py
│       ├── auth.py             # Authentication & errors
│       └── mcp.py              # MCP tool support
├── tests/                      # Test suite
│   ├── __init__.py
│   ├── conftest.py            # Pytest fixtures
│   ├── test_api.py            # API endpoint tests
│   ├── test_translator.py     # Translation logic tests
│   └── test_client.py         # Integration tests
├── scripts/                    # Utility scripts
│   └── run.py                 # Development runner
├── docs/                       # Documentation
│   ├── README.md              # Main documentation
│   └── ARCHITECTURE.md        # Architecture decisions
├── requirements.txt            # Dependencies
├── setup.py                   # Package setup (legacy)
├── pyproject.toml             # Modern package config
├── Makefile                   # Development commands
└── .env.example               # Example configuration
```

## Development Setup

### 1. Prerequisites

- Python 3.8 or higher
- pip (Python package installer)
- make (optional, for convenience commands)

### 2. Clone and Install

```bash
# Clone the repository
git clone <repository-url>
cd dataiku-proxy

# Set up development environment
make dev-setup
# OR manually:
pip install -e ".[dev,test]"
```

### 3. Configuration

```bash
# Copy example configuration
cp .env.example .env

# Edit configuration with your Dataiku DSS details
vim .env
```

Required configuration:
```env
DATAIKU_BASE_URL=http://your-dss-server:8080
DATAIKU_PROJECT_KEY=YOUR_PROJECT_KEY
DATAIKU_API_KEY=YOUR_DSS_API_KEY
MODEL_MAPPING='{"claude-3-5-sonnet-20241022": "your_dataiku_llm_id"}'
```

### 4. Run Development Server

```bash
# Using make
make run-dev

# OR using scripts
python scripts/run.py --reload

# OR using CLI
dataiku-proxy --reload
```

## Development Workflow

### Code Quality

The project uses several tools to maintain code quality:

```bash
# Format code
make format

# Check formatting
make format-check

# Run linter
make lint

# Type checking
make type-check

# Run all checks
make check-all
```

### Testing

```bash
# Run tests
make test

# Run tests with coverage
make test-cov

# Run specific test file
pytest tests/test_api.py -v

# Run specific test
pytest tests/test_api.py::TestHealthEndpoint::test_health_endpoint_success -v
```

### Building

```bash
# Build package
make build

# Clean build artifacts
make clean
```

## Architecture Overview

### API Layer (`src/dataiku_proxy/api/`)

Contains the FastAPI application and endpoint definitions.

**Key Files:**
- `main.py`: FastAPI app with all endpoints, middleware, and lifecycle management

### Core Layer (`src/dataiku_proxy/core/`)

Business logic and data models.

**Key Files:**
- `config.py`: Configuration management using Pydantic
- `models.py`: Request/response models for both Anthropic and OpenAI formats
- `translator.py`: Format translation between Anthropic and OpenAI APIs

### Client Layer (`src/dataiku_proxy/client/`)

External service integrations.

**Key Files:**
- `dataiku.py`: Client for Dataiku's OpenAI-compatible LLM Mesh API

### Utils Layer (`src/dataiku_proxy/utils/`)

Shared utilities and helpers.

**Key Files:**
- `auth.py`: Authentication, authorization, and error handling
- `mcp.py`: Model Context Protocol (MCP) and tool calling support

## Adding New Features

### 1. New API Endpoint

```python
# In src/dataiku_proxy/api/main.py

@app.get("/v1/new-endpoint")
async def new_endpoint(api_key: str = Depends(verify_api_key)):
    """New endpoint description."""
    try:
        # Implementation
        return {"result": "success"}
    except Exception as e:
        raise ErrorHandler.handle_generic_error(e)
```

### 2. New MCP Tool

```python
# In src/dataiku_proxy/utils/mcp.py

tool_registry.register_tool(
    name="new_tool",
    description="Description of what the tool does",
    input_schema={
        "type": "object",
        "properties": {
            "param": {"type": "string", "description": "Parameter description"}
        },
        "required": ["param"]
    },
    handler=lambda input_data: f"Result: {input_data.get('param')}"
)
```

### 3. New Configuration Option

```python
# In src/dataiku_proxy/core/config.py

class Settings(BaseSettings):
    # Existing settings...
    new_setting: str = Field("default_value", env="NEW_SETTING")
```

```bash
# In .env.example
NEW_SETTING=example_value
```

## Testing Guidelines

### Unit Tests

Test individual components in isolation:

```python
def test_translation_function():
    """Test format translation logic."""
    translator = FormatTranslator()
    result = translator.anthropic_to_openai_request(sample_request)
    assert result.model == "expected_model"
```

### Integration Tests

Test component interactions:

```python
@patch("dataiku_proxy.client.dataiku.DataikuClient.create_completion_async")
def test_end_to_end_request(mock_client, test_client):
    """Test complete request flow."""
    mock_client.return_value = sample_response
    response = test_client.post("/v1/messages", json=request_data)
    assert response.status_code == 200
```

### Test Coverage

Aim for high test coverage, especially for:
- Format translation logic
- Error handling paths
- Authentication flows
- API endpoint behavior

## Debugging

### Development Server

```bash
# Run with debug logging
dataiku-proxy --log-level debug --reload
```

### Health Checks

```bash
# Check server health
curl http://localhost:8000/health

# Check configuration
curl -H "x-api-key: dev-test-key" http://localhost:8000/config
```

### Logging

The application uses structured logging. Key log points:
- Request/response translation
- Dataiku API interactions
- Error conditions
- Performance metrics

## Performance Considerations

### Async Operations

All I/O operations should be async:

```python
# Good
async def create_completion_async(self, request_data):
    response = await self.async_client.chat.completions.create(**request_data)
    return response.model_dump()

# Avoid
def create_completion_sync(self, request_data):
    response = self.sync_client.chat.completions.create(**request_data)
    return response.model_dump()
```

### Memory Usage

- Use streaming for large responses
- Avoid loading entire responses into memory
- Clean up resources properly

### Connection Management

- Use connection pooling
- Implement proper timeout handling
- Consider connection limits

## Security Guidelines

### API Keys

- Never log API keys
- Use environment variables for secrets
- Implement proper key validation

### Input Validation

- Validate all inputs using Pydantic models
- Sanitize user inputs
- Implement rate limiting (future enhancement)

### Error Handling

- Don't expose internal errors to clients
- Log detailed errors for debugging
- Return appropriate HTTP status codes

## Contributing

### Pull Request Process

1. **Fork and Branch**: Create a feature branch from `main`
2. **Implement**: Add your changes with appropriate tests
3. **Test**: Ensure all tests pass and coverage is maintained
4. **Format**: Run code formatting and linting
5. **Document**: Update documentation if needed
6. **Submit**: Create a pull request with clear description

### Code Review Checklist

- [ ] Code follows project style guidelines
- [ ] All tests pass
- [ ] New functionality has tests
- [ ] Documentation is updated
- [ ] No security vulnerabilities introduced
- [ ] Performance impact considered
- [ ] Error handling is appropriate

### Commit Message Format

```
type(scope): brief description

Longer explanation of the change, if needed.

- List specific changes
- Reference issues: Fixes #123
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

## Common Issues

### Import Errors

If you get import errors, ensure the package is installed in development mode:

```bash
pip install -e .
```

### Configuration Errors

Check that all required environment variables are set:

```bash
python -c "from dataiku_proxy.core.config import settings; print(settings.dict())"
```

### Dataiku Connection Issues

Test Dataiku connectivity:

```bash
curl -H "Authorization: Bearer YOUR_API_KEY" \
     http://your-dss-server/public/api/projects/PROJECT_KEY/llms/openai/v1/models
```

## IDE Setup

### VS Code

Recommended extensions:
- Python
- Pylance
- Black Formatter
- autoDocstring

Settings (`.vscode/settings.json`):
```json
{
    "python.formatting.provider": "black",
    "python.linting.enabled": true,
    "python.linting.flake8Enabled": true,
    "python.testing.pytestEnabled": true,
    "python.testing.pytestArgs": ["tests/"]
}
```

### PyCharm

- Set interpreter to your virtual environment
- Configure Black as the code formatter
- Enable pytest as the test runner
- Set up flake8 as the linter

## Release Process

### Version Management

1. Update version in `pyproject.toml` and `src/dataiku_proxy/__init__.py`
2. Update CHANGELOG.md with release notes
3. Create and push version tag
4. Build and publish package

### Deployment

The proxy can be deployed as:
- Standalone Python application
- Docker container (future)
- Kubernetes deployment (future)
- Cloud functions (future)