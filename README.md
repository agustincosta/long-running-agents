# Long Running Agents Framework

A Python framework for building agents that execute long-running tools asynchronously. When an agent calls a tool, it returns immediately with a "pending" status while a Celery worker executes the actual task. Upon completion, the worker calls back to continue the conversation.

## Architecture

```
User -> /chat -> Agent (LangGraph) -> MCP Client -> MCP Server -> Celery
                      |                                              |
                      v                                              v
              "Tool is running..."                          Execute Tool
                      ^                                              |
                      |______________ /chat/callback <_______________|
```

## Tech Stack

- **Python 3.14+** with uv package manager
- **FastAPI** for the main API
- **MCP SDK** (official Model Context Protocol SDK) for the tool server
- **LangGraph** for agent orchestration with OpenAI LLM
- **Celery + Redis** for async task execution
- **PostgreSQL + SQLAlchemy 2.0** for persistence
- **Pydantic** for models and settings
- **Docker Compose** for local development

## Quick Start

### Prerequisites

- Docker and Docker Compose
- OpenAI API key

### Setup

1. Clone the repository and copy the environment file:

```bash
cp .env.example .env
```

2. Add your OpenAI API key to `.env`:

```bash
OPENAI_API_KEY=your-key-here
```

3. Start all services:

```bash
docker compose up -d
```

4. Run database migrations:

```bash
docker compose exec api uv run alembic upgrade head
```

5. Verify services are running:

```bash
# Health check
curl http://localhost:8000/health

# List available tools
curl http://localhost:8001/tools/list
```

### Usage

Start a conversation:

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is the weather in London?"}'
```

The response will indicate if tools are being executed:

```json
{
  "conversation_id": "uuid-here",
  "message": null,
  "is_complete": false,
  "pending_tool_calls": [
    {
      "tool_call_id": "tc-123",
      "tool_name": "weather",
      "tool_input": {"location": "London"},
      "celery_task_id": "celery-456"
    }
  ]
}
```

After the tool completes, the callback is automatically processed and you can check the conversation history:

```bash
curl http://localhost:8000/api/v1/chat/{conversation_id}/history
```

## Development

### Install dependencies

```bash
uv sync --dev
```

### Run tests

```bash
uv run pytest tests/ -v
```

### Run services locally (without Docker)

```bash
# Start PostgreSQL and Redis (via Docker)
docker compose up -d db redis

# Run API
uv run uvicorn long_running_agents.main:app --reload

# Run MCP server (uses official MCP SDK with streamable-http transport)
uv run python -m mcp_server.main

# Run Celery worker
uv run celery -A worker.celery_app worker --loglevel=info
```

## API Endpoints

### Main API (port 8000)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/api/v1/chat` | POST | Send a message |
| `/api/v1/chat/callback` | POST | Tool result callback (internal) |
| `/api/v1/chat/{id}/history` | GET | Get conversation history |

### MCP Server (port 8001)

The MCP server uses the official MCP SDK with streamable-http transport.

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/mcp` | POST | MCP protocol endpoint (tools/list, tools/call) |

The server exposes tools via the MCP protocol:
- `get_weather` - Get weather for a location
- `translate_text` - Translate text between languages

## Services

| Service | Port | Description |
|---------|------|-------------|
| api | 8000 | Main FastAPI application |
| mcp | 8001 | MCP tool server |
| worker | - | Celery worker |
| db | 5432 | PostgreSQL |
| redis | 6379 | Redis (Celery broker) |
| flower | 5555 | Celery monitoring |

## Available Tools

### get_weather
Get current weather information for a location. This is an async tool that submits to Celery.

```json
{
  "name": "get_weather",
  "arguments": {
    "location": "London",
    "units": "celsius"
  }
}
```

### translate_text
Translate text to another language. This is an async tool that submits to Celery.

```json
{
  "name": "translate_text",
  "arguments": {
    "text": "Hello",
    "target_language": "spanish",
    "source_language": "english"
  }
}
```

## License

MIT
