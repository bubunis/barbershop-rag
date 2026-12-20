"""Tests for mcp_client.py: MCP tools become LangChain tools that call the server."""

import asyncio

from mcp import Client

import mcp_server
from mcp_client import load_tools, server_parameters


def run_tool(server, tool_name, arguments):
    """Connect to an MCP server, load its tools, and run one of them like the agent would."""

    async def run():
        async with Client(server) as client:
            tools = {tool.name: tool for tool in await load_tools(client)}
            return await tools[tool_name].ainvoke(arguments)

    return asyncio.run(run())


def test_each_mcp_tool_becomes_a_langchain_tool():
    async def load():
        async with Client(mcp_server.server) as client:
            return {tool.name: tool for tool in await load_tools(client)}

    tools = asyncio.run(load())
    assert set(tools) == {"search_reviews", "list_shops"}
    assert "city" in tools["list_shops"].args  # the argument schema came from the server
    assert "rating" in tools["list_shops"].description


def test_langchain_tool_calls_the_mcp_server():
    output = run_tool(mcp_server.server, "list_shops", {"city": "Den Haag"})
    assert "Barbier Hofkwartier" in output


def test_tool_errors_go_back_to_the_agent_as_text():
    # No question: the server says what's wrong, and the agent gets that message
    # back instead of a crash, so it can try again.
    output = run_tool(mcp_server.server, "search_reviews", {"how_many": 3})
    assert "question" in output


def test_server_process_gets_the_ollama_settings(monkeypatch):
    monkeypatch.setenv("EMBED_MODEL", "nomic-embed-text")
    monkeypatch.setenv("OLLAMA_HOST", "http://ollama:11434")
    monkeypatch.setenv("SOME_SECRET", "not-for-the-server")
    assert server_parameters().env == {
        "EMBED_MODEL": "nomic-embed-text",
        "OLLAMA_HOST": "http://ollama:11434",
    }


def test_server_runs_as_a_separate_process():
    # The real setup: start mcp_server.py as a subprocess and talk over stdin/stdout.
    output = run_tool(server_parameters(), "list_shops", {"province": "Zeeland"})
    assert "Middelburg" in output
