"""Step 1: read the barber shop reviews from the CSV file.

Each row in the CSV becomes one LangChain Document. A Document has two parts:
- page_content: the text that gets turned into a vector (embedded)
- metadata: extra facts we keep next to the text (city, rating, price, ...)
"""

import csv
from pathlib import Path

from langchain_core.documents import Document

# The CSV lives in the data folder next to this file.
CSV_PATH = Path(__file__).parent / "data" / "barbershop_reviews.csv"


def load_reviews(csv_path=CSV_PATH):
    """Read the CSV file and return a list of rows. Each row is a dict."""
    with open(csv_path, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def review_to_document(row, row_number):
    """Turn one CSV row into one Document."""
    # We put the shop, city and province in the text as well as the review.
    # That way a question like "good fade in Zwolle?" also matches on the city.
    text = (
        f"{row['shop_name']} in {row['city']} ({row['province']}). "
        f"Service: {row['service']}, {row['price_eur']} euro. "
        f"Rating: {row['rating']}/5. "
        f"Review: {row['review']}"
    )

    metadata = {
        "shop_name": row["shop_name"],
        "city": row["city"],
        "province": row["province"],
        "date": row["date"],
        "rating": int(row["rating"]),
        "price_eur": float(row["price_eur"]),
        "service": row["service"],
    }

    return Document(page_content=text, metadata=metadata, id=str(row_number))


def load_documents(csv_path=CSV_PATH):
    """Read the CSV file and return one Document per review."""
    rows = load_reviews(csv_path)
    documents = []
    for row_number, row in enumerate(rows):
        documents.append(review_to_document(row, row_number))
    return documents
