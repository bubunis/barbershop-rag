"""Tests for mcp_server.py, through a real MCP client, without Ollama.

Client(mcp_server.server) connects to the server inside this Python process,
so the tests use the real MCP protocol but stay fast.
"""

import asyncio

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding
from mcp import Client

import mcp_server
from reviews import load_reviews
from vector import get_retriever


def call_tool(name, arguments=None):
    """Call one tool on the MCP server and return the result."""

    async def call():
        async with Client(mcp_server.server) as client:
            return await client.call_tool(name, arguments or {})

    return asyncio.run(call())


def output(result):
    """The tool's return value, as the client received it."""
    return result.structured_content["result"]


@pytest.fixture
def fake_search(monkeypatch, tmp_path):
    """Make search_reviews use fake embeddings instead of Ollama."""
    retriever = get_retriever(DeterministicFakeEmbedding(size=64), tmp_path)
    monkeypatch.setattr(mcp_server, "review_retriever", lambda: retriever)


def test_server_offers_two_tools():
    async def list_tools():
        async with Client(mcp_server.server) as client:
            return (await client.list_tools()).tools

    names = {tool.name for tool in asyncio.run(list_tools())}
    assert names == {"search_reviews", "list_shops"}


def test_list_shops_without_filter_gives_every_shop():
    shops = output(call_tool("list_shops"))
    assert len(shops) == len({row["shop_name"] for row in load_reviews()})


def test_list_shops_by_city():
    shops = output(call_tool("list_shops", {"city": "Den Haag"}))
    assert {shop["shop_name"] for shop in shops} == {
        "Barbier Hofkwartier",
        "Kapper Scheveningen Haven",
    }


def test_list_shops_ignores_upper_and_lower_case():
    lower = output(call_tool("list_shops", {"province": "noord-brabant"}))
    normal = output(call_tool("list_shops", {"province": "Noord-Brabant"}))
    assert lower == normal
    assert len(lower) > 0


def test_list_shops_averages_the_ratings():
    shops = output(call_tool("list_shops", {"city": "Den Haag"}))
    hofkwartier = next(shop for shop in shops if shop["shop_name"] == "Barbier Hofkwartier")
    assert hofkwartier["average_rating"] == 4.0  # reviews of 5 and 3 stars
    assert hofkwartier["number_of_reviews"] == 2


def test_list_shops_puts_the_best_rated_first():
    ratings = [shop["average_rating"] for shop in output(call_tool("list_shops"))]
    assert ratings == sorted(ratings, reverse=True)


def test_list_shops_for_an_unknown_city_is_empty():
    assert output(call_tool("list_shops", {"city": "Atlantis"})) == []


def test_search_reviews_returns_as_many_as_asked(fake_search):
    reviews = output(call_tool("search_reviews", {"question": "skin fade", "how_many": 3}))
    assert len(reviews) == 3
    assert set(reviews[0]) == {
        "shop_name",
        "city",
        "province",
        "date",
        "rating",
        "price_eur",
        "service",
        "text",
    }


def test_search_reviews_never_returns_more_than_10(fake_search):
    reviews = output(call_tool("search_reviews", {"question": "skin fade", "how_many": 50}))
    assert len(reviews) == 10


def test_missing_input_gives_a_tool_error():
    result = call_tool("search_reviews", {"how_many": 3})  # no question
    assert result.is_error
