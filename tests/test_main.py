"""Tests for main.py: the agent uses the MCP server's tools, without Ollama.

A fake chat model stands in for llama3.2. It first asks for a tool call and
then gives a fixed answer. That way we can check that the tool call really
went to the MCP server and that its result came back to the agent.
"""

import asyncio

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, ToolMessage
from mcp import Client

import mcp_server
from main import SYSTEM_PROMPT, answer_question, build_agent
from mcp_client import load_tools

FINAL_ANSWER = "Try Barbier Hofkwartier in Den Haag."


class FakeChatModel(GenericFakeChatModel):
    """Plays back the messages we give it. It accepts the tools but doesn't look at them."""

    def bind_tools(self, tools, **kwargs):
        return self


def fake_llm():
    return FakeChatModel(
        messages=iter(
            [
                AIMessage(
                    content="",
                    tool_calls=[{"name": "list_shops", "args": {"city": "Den Haag"}, "id": "1"}],
                ),
                AIMessage(content=FINAL_ANSWER),
            ]
        )
    )


def run_agent(question):
    """Build the agent with the MCP server's tools and the fake LLM, and ask one question."""

    async def run():
        async with Client(mcp_server.server) as client:
            agent = build_agent(fake_llm(), await load_tools(client))
            full_result = await agent.ainvoke({"messages": [{"role": "user", "content": question}]})
            return full_result["messages"]

    return asyncio.run(run())


def test_agent_calls_the_mcp_tool_and_gets_the_result():
    messages = run_agent("Which barber in Den Haag is best?")
    tool_messages = [message for message in messages if isinstance(message, ToolMessage)]
    assert len(tool_messages) == 1
    assert tool_messages[0].name == "list_shops"
    assert "Barbier Hofkwartier" in tool_messages[0].content  # data from the MCP server


def test_answer_question_returns_the_final_answer():
    async def ask():
        async with Client(mcp_server.server) as client:
            agent = build_agent(fake_llm(), await load_tools(client))
            return await answer_question(agent, "Which barber in Den Haag is best?")

    assert asyncio.run(ask()) == FINAL_ANSWER


def test_system_prompt_tells_the_llm_about_both_tools():
    assert "list_shops" in SYSTEM_PROMPT
    assert "search_reviews" in SYSTEM_PROMPT
