"""Step 2: store the reviews in a vector database so we can search them.

- Ollama turns each review into a vector (a list of numbers). This is called embedding.
- Chroma saves those vectors in a folder on disk (chroma_db/).

The first run embeds all reviews, which takes a little while.
Later runs reuse the saved database and start fast.
"""

import os
from pathlib import Path

from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings

from reviews import load_documents

# Pick another embedding model with an environment variable, for example:
#   EMBED_MODEL=nomic-embed-text python main.py
EMBED_MODEL = os.getenv("EMBED_MODEL", "mxbai-embed-large")

# One database folder per embedding model, because vectors from
# different models can't be mixed in the same database.
DB_FOLDER = Path(__file__).parent / "chroma_db" / EMBED_MODEL.replace(":", "-")

COLLECTION_NAME = "barbershop_reviews"

# How many reviews we hand to the LLM for each question.
NUMBER_OF_REVIEWS = 5


def build_vector_store(embeddings, db_folder=DB_FOLDER):
    """Open the Chroma database and fill it with the reviews if it is empty."""
    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        persist_directory=str(db_folder),
        embedding_function=embeddings,
    )

    # Ask for one stored item. If nothing comes back, the database is empty.
    # (Checking the contents is safer than checking if the folder exists:
    # if a first run crashes halfway, the folder exists but holds no reviews.)
    is_empty = len(vector_store.get(limit=1)["ids"]) == 0

    if is_empty:
        documents = load_documents()
        ids = [document.id for document in documents]
        vector_store.add_documents(documents=documents, ids=ids)

    return vector_store


def get_retriever(embeddings=None, db_folder=DB_FOLDER, k=NUMBER_OF_REVIEWS):
    """Return a retriever. Give it a question and it returns the k closest reviews."""
    # The tests pass in fake embeddings. Normal runs use Ollama.
    if embeddings is None:
        embeddings = OllamaEmbeddings(model=EMBED_MODEL)

    vector_store = build_vector_store(embeddings, db_folder)
    return vector_store.as_retriever(search_kwargs={"k": k})
