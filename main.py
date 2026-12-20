"""Step 5: the agent. It answers questions about barber shops with a local LLM.

The agent doesn't read the reviews itself. It starts the MCP server
(mcp_server.py) and uses that server's tools. For every question:
1. the LLM (llama3.2 through Ollama) decides which tool to call, and with what input
2. the tool runs on the MCP server and sends back its result
3. the LLM reads the result and writes the answer (or calls another tool first)

Run it with:  uv run main.py
"""

import asyncio
import os

from langchain.agents import create_agent
from langchain_ollama import ChatOllama
from mcp import Client

from mcp_client import load_tools, server_parameters

# Pick another LLM with an environment variable, for example:
#   LLM_MODEL=llama3.2:1b uv run main.py
# The model must support tool calling (llama3.2 does).
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2")

SYSTEM_PROMPT = """You help people find a good barber shop in the Netherlands.
Always use the tools to look up shops and reviews, and answer only from what they return.
Use list_shops for ratings and for shops in a city or province.
Use search_reviews for questions about services, prices, opening times or experiences.
When you recommend a shop, give its name and city.
If the tools don't answer the question, say that you don't know."""


def build_agent(llm, tools):
    """Create an agent that can call the tools while it works out an answer."""
    return create_agent(llm, tools, system_prompt=SYSTEM_PROMPT)


async def answer_question(agent, question):
    """Run the agent on one question and return its final answer."""
    result = await agent.ainvoke({"messages": [{"role": "user", "content": question}]})
    return result["messages"][-1].content


async def main():
    print("Starting the MCP server and loading the reviews (the first run takes a minute)...")
    async with Client(server_parameters()) as client:
        tools = await load_tools(client)
        agent = build_agent(ChatOllama(model=LLM_MODEL), tools)

        print("Ask anything about barber shops in the Netherlands. Type q to quit.")
        while True:
            # input() waits for typing. Running it in a thread keeps the
            # connection to the MCP server working in the meantime.
            question = (await asyncio.to_thread(input, "\nYour question: ")).strip()
            if question.lower() == "q":
                break
            if question == "":
                continue
            print()
            print(await answer_question(agent, question))


if __name__ == "__main__":
    asyncio.run(main())
