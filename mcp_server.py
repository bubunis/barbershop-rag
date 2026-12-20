"""Step 3: an MCP server that offers the barber shop data as tools.

MCP (Model Context Protocol) is a standard way for an AI agent to find and
call tools. This server has two tools:
- search_reviews: finds the reviews closest in meaning to a question (RAG search)
- list_shops: lists shops with their average rating, filtered by city or province

The agent in main.py starts this server and uses these tools. Any other MCP
client can use them too.

Run it on its own with:  uv run mcp_server.py
It talks over stdin/stdout, so it waits silently for a client to connect.
"""

from functools import cache
from statistics import mean
from typing import TypedDict

from mcp.server.mcpserver import MCPServer

from reviews import load_reviews
from vector import get_retriever

# log_level="WARNING": stay quiet unless something goes wrong.
# The server's log goes to the terminal of whoever started it.
server = MCPServer(
    name="barbershops",
    instructions="Reviews of barber shops in all 12 provinces of the Netherlands (dummy data).",
    log_level="WARNING",
)

MAX_REVIEWS = 10


# These describe what each tool returns. MCP clients see them as the output schema.
class Review(TypedDict):
    shop_name: str
    city: str
    province: str
    date: str
    rating: int
    price_eur: float
    service: str
    text: str


class Shop(TypedDict):
    shop_name: str
    city: str
    province: str
    average_rating: float
    number_of_reviews: int


@cache
def review_retriever():
    """Open the vector database once, the first time a search needs it."""
    return get_retriever()


@server.tool()
def search_reviews(question: str, how_many: int = 5) -> list[Review]:
    """Find the reviews that best match a question, for example
    'good skin fade in Utrecht' or 'barber that takes cash'."""
    how_many = max(1, min(how_many, MAX_REVIEWS))  # keep it between 1 and 10
    documents = review_retriever().invoke(question, k=how_many)
    return [{**document.metadata, "text": document.page_content} for document in documents]


@server.tool()
def list_shops(city: str = "", province: str = "") -> list[Shop]:
    """List barber shops with their average rating, best first.
    Filter by city or province (for example 'Den Haag' or 'Noord-Brabant'),
    or leave both empty to list every shop."""
    ratings = {}  # shop name -> list of ratings
    places = {}  # shop name -> (city, province)

    for row in load_reviews():
        if city and row["city"].lower() != city.lower():
            continue
        if province and row["province"].lower() != province.lower():
            continue
        ratings.setdefault(row["shop_name"], []).append(int(row["rating"]))
        places[row["shop_name"]] = (row["city"], row["province"])

    shops = []
    for shop_name, shop_ratings in ratings.items():
        shop_city, shop_province = places[shop_name]
        shops.append(
            {
                "shop_name": shop_name,
                "city": shop_city,
                "province": shop_province,
                "average_rating": round(mean(shop_ratings), 1),
                "number_of_reviews": len(shop_ratings),
            }
        )

    shops.sort(key=lambda shop: shop["average_rating"], reverse=True)
    return shops


if __name__ == "__main__":
    server.run()  # stdio transport by default
