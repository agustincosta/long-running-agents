"""Tests for agent components."""


from long_running_agents.agent.state import AgentState, PendingToolCall


class TestAgentState:
    """Tests for AgentState."""

    def test_state_initialization(self):
        """Test creating an agent state."""
        state: AgentState = {
            "messages": [],
            "conversation_id": "conv-123",
            "pending_tool_calls": [],
            "waiting_for_tools": False,
            "should_interrupt": False,
            "error": None,
        }
        assert state["conversation_id"] == "conv-123"
        assert state["waiting_for_tools"] is False
        assert state["messages"] == []

    def test_pending_tool_call(self):
        """Test PendingToolCall structure."""
        tool_call: PendingToolCall = {
            "tool_call_id": "tc-123",
            "tool_name": "weather",
            "tool_input": {"location": "London"},
            "celery_task_id": "celery-456",
        }
        assert tool_call["tool_name"] == "weather"
        assert tool_call["tool_input"]["location"] == "London"


class TestMCPClient:
    """Tests for MCP client."""

    def test_client_initialization(self):
        """Test MCP client initialization."""
        from long_running_agents.agent.mcp_client import MCPClient

        client = MCPClient(base_url="http://test:8001")
        assert client.base_url == "http://test:8001"
        assert client._tools_cache is None

    def test_tools_to_openai_format(self):
        """Test converting MCP tools to OpenAI format."""
        from long_running_agents.agent.mcp_client import MCPClient

        client = MCPClient()
        mcp_tools = [
            {
                "name": "weather",
                "description": "Get weather information",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "location": {"type": "string"},
                        "tool_call_id": {"type": "string"},
                    },
                    "required": ["location", "tool_call_id"],
                },
            }
        ]

        openai_tools = client.get_tools_as_openai_format(mcp_tools)

        assert len(openai_tools) == 1
        assert openai_tools[0]["type"] == "function"
        assert openai_tools[0]["function"]["name"] == "weather"
        assert openai_tools[0]["function"]["description"] == "Get weather information"
        # tool_call_id should be filtered out
        properties = openai_tools[0]["function"]["parameters"]["properties"]
        assert "location" in properties
        assert "tool_call_id" not in properties

    def test_tools_to_openai_format_without_tool_call_id(self):
        """Test converting tools without tool_call_id in schema."""
        from long_running_agents.agent.mcp_client import MCPClient

        client = MCPClient()
        mcp_tools = [
            {
                "name": "simple_tool",
                "description": "A simple tool",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "param1": {"type": "string"},
                    },
                    "required": ["param1"],
                },
            }
        ]

        openai_tools = client.get_tools_as_openai_format(mcp_tools)

        assert len(openai_tools) == 1
        properties = openai_tools[0]["function"]["parameters"]["properties"]
        assert "param1" in properties

    def test_tools_to_openai_format_empty_schema(self):
        """Test converting tools with empty input schema."""
        from long_running_agents.agent.mcp_client import MCPClient

        client = MCPClient()
        mcp_tools = [
            {
                "name": "no_params_tool",
                "description": "Tool with no parameters",
                "inputSchema": {},
            }
        ]

        openai_tools = client.get_tools_as_openai_format(mcp_tools)

        assert len(openai_tools) == 1
        assert openai_tools[0]["function"]["name"] == "no_params_tool"
