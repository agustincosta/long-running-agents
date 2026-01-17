"""LangGraph agent definition."""

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, StateGraph

from long_running_agents.config import get_settings

from .nodes import agent_node, should_continue, tool_router_node
from .state import AgentState

settings = get_settings()


def create_agent_graph(checkpointer: AsyncPostgresSaver | None = None) -> StateGraph:
    """
    Create the LangGraph agent graph.

    The graph has the following structure:
    - agent: Invokes the LLM with tool definitions
    - tools: Routes tool calls to MCP server for async execution
    - Conditional edges based on whether tools were called

    Args:
        checkpointer: Optional checkpointer for persistence

    Returns:
        Compiled StateGraph
    """
    # Create the graph
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_router_node)

    # Set entry point
    graph.set_entry_point("agent")

    # Add conditional edges from agent
    graph.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "end": END,
        },
    )

    # Tools always end (to wait for async callback)
    graph.add_edge("tools", END)

    # Compile with checkpointer if provided
    if checkpointer:
        return graph.compile(checkpointer=checkpointer)

    return graph.compile()


async def get_checkpointer() -> AsyncPostgresSaver:
    """Get an async PostgreSQL checkpointer."""
    return AsyncPostgresSaver.from_conn_string(settings.database_url_sync)
