"""Step 4: connect the agent to the MCP server.

The agent is built with LangChain, and the tools live on the MCP server.
This file is the bridge between the two: it asks the MCP server which tools
it has, and wraps each one in a LangChain tool. When the agent calls such a
tool, the call goes to the MCP server, and the server's answer comes back.
"""

import os
import sys
from pathlib import Path

from langchain_core.tools import StructuredTool, ToolException
from mcp import StdioServerParameters

SERVER_SCRIPT = Path(__file__).parent / "mcp_server.py"


def server_parameters():
    """How to start the MCP server: run mcp_server.py with this same Python.

    The server only gets a few safe environment variables by default
    (HOME, PATH, ...), so we pass on the ones it needs to reach Ollama.
    """
    env = {name: os.environ[name] for name in ("EMBED_MODEL", "OLLAMA_HOST") if name in os.environ}
    return StdioServerParameters(command=sys.executable, args=[str(SERVER_SCRIPT)], env=env)


def wrap_mcp_tool(client, mcp_tool):
    """Turn one MCP tool into a LangChain tool that calls the MCP server."""

    async def call_mcp_tool(**arguments):
        result = await client.call_tool(mcp_tool.name, arguments)
        text = "\n".join(block.text for block in result.content if block.type == "text")
        if result.is_error:
            # The agent sees this message and can try again with better input.
            raise ToolException(text)
        return text

    return StructuredTool(
        name=mcp_tool.name,
        description=mcp_tool.description or "",
        args_schema=mcp_tool.input_schema,  # the server's JSON schema for the arguments
        coroutine=call_mcp_tool,
        handle_tool_error=True,  # send errors back to the agent instead of crashing
    )


async def load_tools(client):
    """Ask the MCP server for its tools and return them as LangChain tools."""
    result = await client.list_tools()
    return [wrap_mcp_tool(client, mcp_tool) for mcp_tool in result.tools]
