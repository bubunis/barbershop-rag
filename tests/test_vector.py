"""Tests for vector.py, without Ollama.

DeterministicFakeEmbedding is a stand-in for a real embedding model.
It gives the same text the same vector every time, but the vectors carry
no meaning. That's enough to test that storing and searching work.
"""

from langchain_core.embeddings import DeterministicFakeEmbedding

from reviews import load_documents
from vector import build_vector_store, get_retriever

FAKE_EMBEDDINGS = DeterministicFakeEmbedding(size=64)


class EmbeddingsThatRefuseToEmbedReviews(DeterministicFakeEmbedding):
    """Fails the test if anyone asks it to embed the reviews."""

    def embed_documents(self, texts):
        raise AssertionError("The reviews were embedded again, but they were already saved")


def test_first_run_stores_every_review(tmp_path):
    vector_store = build_vector_store(FAKE_EMBEDDINGS, tmp_path)
    stored_ids = vector_store.get()["ids"]
    assert len(stored_ids) == len(load_documents())


def test_second_run_reuses_the_saved_reviews(tmp_path):
    build_vector_store(FAKE_EMBEDDINGS, tmp_path)
    # The second run must not embed anything, because the reviews are already saved.
    vector_store = build_vector_store(EmbeddingsThatRefuseToEmbedReviews(size=64), tmp_path)
    stored_ids = vector_store.get()["ids"]
    assert len(stored_ids) == len(load_documents())


def test_retriever_returns_k_reviews(tmp_path):
    retriever = get_retriever(FAKE_EMBEDDINGS, tmp_path, k=3)
    results = retriever.invoke("Where can I get a skin fade in Utrecht?")
    assert len(results) == 3


def test_searching_with_the_exact_text_finds_that_review(tmp_path):
    target = load_documents()[10]
    retriever = get_retriever(FAKE_EMBEDDINGS, tmp_path, k=1)
    results = retriever.invoke(target.page_content)
    assert results[0].page_content == target.page_content
