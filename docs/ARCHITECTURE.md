# Architecture Documentation

## Project Overview

This document outlines the architectural decisions and options considered for creating a proxy that translates Anthropic API calls to Dataiku DSS LLM Mesh, enabling the use of Dataiku's LLM models through an Anthropic-compatible interface with streaming, tool calling, and MCP support.

## Problem Statement

**Goal**: Use Dataiku DSS LLM models through an Anthropic-compatible API interface, supporting:
- Streaming and non-streaming responses
- Model Context Protocol (MCP) and tool calling
- Authentication and error handling
- Production-ready reliability

**Challenge**: Dataiku DSS does not provide a native Anthropic-compatible REST API, only:
- Python SDK (`dataikuapi`)
- OpenAI-compatible LLM Mesh API (discovered during research)

## Research Findings

### Dataiku DSS Capabilities
- **LLM Mesh**: Provides OpenAI-compatible API at `/public/api/projects/PROJECT_KEY/llms/openai/v1/`
- **Streaming**: Supports OpenAI-style streaming responses
- **Authentication**: Uses DSS API keys with HTTP Basic Auth
- **Python SDK**: Rich `dataikuapi` library for comprehensive DSS integration

### Anthropic API Requirements
- **Endpoint**: `/v1/messages` with specific request/response format
- **Authentication**: `x-api-key` header
- **Streaming**: Server-Sent Events (SSE) format
- **Tools**: Anthropic-specific tool calling format

## Architectural Options Considered

### Option 1: Pure Dataiku Python SDK Proxy ❌
**Architecture**: FastAPI → `dataikuapi` Python SDK → DSS

**Pros**:
- Direct access to all Dataiku functionality
- No dependency on deployed API endpoints
- Flexible model management

**Cons**:
- Requires complex model loading and prediction logic
- No streaming support through SDK
- Higher complexity and maintenance overhead
- Performance limitations

**Decision**: Rejected due to complexity and lack of streaming support.

### Option 2: REST-to-REST Proxy ⚠️
**Architecture**: Anthropic API → HTTP Proxy → Deployed DSS API Endpoints

**Pros**:
- Simple HTTP translation
- Works with existing deployments
- Lower complexity

**Cons**:
- Requires pre-deployed DSS models as API endpoints
- Less flexible
- Limited to available deployed models
- No access to Dataiku's OpenAI-compatible LLM Mesh

**Decision**: Viable but limited approach, not chosen due to flexibility constraints.

### Option 3: FastAPI + Dataiku OpenAI API (Selected) ✅
**Architecture**: Anthropic API → FastAPI Proxy → Dataiku OpenAI-compatible LLM Mesh

**Pros**:
- Leverages Dataiku's existing OpenAI compatibility
- Full streaming support
- Simpler translation layer (OpenAI ↔ Anthropic vs custom format)
- Production-ready Dataiku infrastructure
- Comprehensive error handling
- Tool calling support through OpenAI functions

**Cons**:
- Requires Dataiku 13.2+ with LLM Mesh
- Dependent on Dataiku's OpenAI API implementation

**Decision**: **Selected** - Best balance of functionality, maintainability, and performance.

## Selected Architecture Deep Dive

### High-Level Flow
```
Client Request (Anthropic Format)
    ↓
FastAPI Proxy Server
    ↓
Format Translation Layer
    ↓
Dataiku OpenAI-compatible API
    ↓
Dataiku LLM Mesh
    ↓
LLM Model Response
    ↓
Response Translation
    ↓
Client Response (Anthropic Format)
```

### Core Components

#### 1. **FastAPI Application** (`main.py`)
- **Responsibility**: HTTP server, routing, authentication
- **Endpoints**: `/v1/messages`, `/v1/models`, `/v1/tools`, `/health`
- **Features**: Async request handling, streaming support, error handling

#### 2. **Translation Layer** (`translator.py`)
- **Responsibility**: Format conversion between Anthropic and OpenAI
- **Key Translations**:
  - Message formats: Anthropic messages ↔ OpenAI chat completions
  - Tool calling: Anthropic tools ↔ OpenAI functions
  - Streaming: Anthropic SSE ↔ OpenAI chunks
  - Authentication headers

#### 3. **Dataiku Client** (`dataiku_client.py`)
- **Responsibility**: Interface with Dataiku's OpenAI-compatible API
- **Features**: Sync/async clients, streaming support, connection management
- **Libraries**: OpenAI Python client configured for Dataiku endpoints

#### 4. **MCP Support** (`mcp_support.py`)
- **Responsibility**: Model Context Protocol and tool calling
- **Features**: Tool registry, format validation, built-in tools
- **Tools**: Calculator, Echo (extensible)

#### 5. **Authentication & Error Handling** (`auth.py`)
- **Responsibility**: API key validation, comprehensive error handling
- **Features**: Development keys, production auth, Dataiku-specific error mapping

### Key Design Decisions

#### Format Translation Strategy
**Decision**: Bidirectional translation between Anthropic and OpenAI formats
**Rationale**: 
- Dataiku already speaks OpenAI format
- Smaller translation surface area than custom formats
- Reuse existing OpenAI tooling and libraries

#### Streaming Implementation
**Decision**: Async generators with FastAPI StreamingResponse
**Rationale**:
- Native FastAPI streaming support
- Efficient memory usage
- Real-time response delivery

#### Tool Calling Approach
**Decision**: Translate Anthropic tools to OpenAI functions
**Rationale**:
- Leverage Dataiku's existing function calling support
- MCP compatibility through translation layer
- Extensible tool registry system

#### Authentication Model
**Decision**: API key-based with development/production modes
**Rationale**:
- Simple integration
- Development-friendly
- Production-ready authentication hooks

#### Configuration Management
**Decision**: Environment-based configuration with validation
**Rationale**:
- 12-factor app compliance
- Easy deployment across environments
- Runtime validation and health checks

## Technology Stack

### Core Technologies
- **FastAPI**: Modern async web framework
- **OpenAI Python Client**: For Dataiku LLM Mesh integration
- **Pydantic**: Data validation and serialization
- **httpx**: Async HTTP client
- **sse-starlette**: Server-Sent Events support

### Dependencies
```
fastapi==0.104.1          # Web framework
uvicorn==0.24.0           # ASGI server
httpx==0.25.2             # Async HTTP client
pydantic==2.5.0           # Data validation
openai==1.3.7             # Dataiku integration
python-dotenv==1.0.0      # Configuration
sse-starlette==1.6.5      # Streaming support
```

## Deployment Considerations

### Environment Requirements
- Python 3.8+
- Access to Dataiku DSS 13.2+ with LLM Mesh
- Network connectivity to DSS instance
- Valid DSS API key with LLM permissions

### Configuration
- **Required**: `DATAIKU_BASE_URL`, `DATAIKU_PROJECT_KEY`, `DATAIKU_API_KEY`
- **Optional**: Model mappings, proxy host/port settings
- **Validation**: Startup-time configuration validation

### Scalability
- **Horizontal**: Multiple proxy instances behind load balancer
- **Vertical**: Async architecture supports high concurrency
- **Caching**: Potential for response caching (not implemented)

### Security
- API key authentication
- No storage of sensitive data
- Proxy-only architecture (no data persistence)
- Configurable authentication backends

## Future Enhancements

### Potential Improvements
1. **Caching Layer**: Response caching for repeated queries
2. **Rate Limiting**: Per-client rate limiting and quotas
3. **Metrics**: Prometheus metrics and observability
4. **Load Balancing**: Multiple Dataiku backend support
5. **WebSockets**: Real-time bidirectional communication
6. **Custom Tools**: Enhanced MCP tool ecosystem

### Alternative Architectures
1. **gRPC Backend**: For high-performance scenarios
2. **Message Queue**: Async processing with Redis/RabbitMQ
3. **Microservices**: Separate translation and routing services
4. **Edge Deployment**: CDN-based proxy deployment

## Performance Characteristics

### Latency
- **Translation Overhead**: ~1-5ms per request
- **Network Hops**: Client → Proxy → Dataiku (2 hops)
- **Streaming**: Near real-time with minimal buffering

### Throughput
- **Concurrent Requests**: Limited by Dataiku backend capacity
- **Memory Usage**: Low memory footprint (async architecture)
- **CPU Usage**: Minimal (primarily I/O bound)

### Bottlenecks
- **Dataiku API Limits**: Backend rate limiting
- **Network Latency**: Proxy-to-Dataiku connection
- **Translation Complexity**: Complex tool calling scenarios

## Testing Strategy

### Test Coverage
- **Unit Tests**: Format translation logic
- **Integration Tests**: End-to-end API functionality  
- **Load Tests**: Performance and concurrency testing
- **Health Checks**: Configuration and connectivity validation

### Test Implementation
- **Test Client** (`test_client.py`): Comprehensive API testing
- **Mock Backends**: Dataiku API mocking for unit tests
- **Continuous Testing**: Automated test execution

## Monitoring and Observability

### Health Monitoring
- `/health` endpoint with detailed diagnostics
- Configuration validation
- Dataiku connectivity checks
- Component status reporting

### Logging Strategy
- **Structured Logging**: JSON-formatted logs
- **Request Tracing**: Request ID propagation
- **Error Tracking**: Detailed error context
- **Performance Metrics**: Response time tracking

## Conclusion

The selected architecture provides a robust, maintainable, and feature-complete solution for bridging Anthropic and Dataiku APIs. The decision to leverage Dataiku's OpenAI-compatible LLM Mesh significantly simplified the implementation while maintaining full functionality including streaming, tool calling, and MCP support.

The modular design allows for future enhancements and alternative deployment strategies while providing a solid foundation for production use.