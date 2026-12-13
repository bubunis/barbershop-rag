"""End-to-end tests with the real Ollama models.

They need Ollama running with the models pulled. When Ollama isn't running
they are skipped, so plain `pytest` still passes on a machine without it.
GitHub Actions installs Ollama and runs them in the "ollama-tests" job.
"""

import os
import urllib.request

import pytest
from langchain_ollama import OllamaLLM

from main import LLM_MODEL, answer_question, build_chain
from vector import get_retriever

# Ollama's own client reads OLLAMA_HOST too, so the tests and the app agree.
OLLAMA_URL = os.getenv("OLLAMA_HOST", "http://localhost:11434")


def ollama_is_running():
    try:
        urllib.request.urlopen(OLLAMA_URL, timeout=2)
        return True
    except OSError:
        return False


# These two marks apply to every test in this file.
pytestmark = [
    pytest.mark.ollama,
    pytest.mark.skipif(not ollama_is_running(), reason="Ollama is not running"),
]


@pytest.fixture(scope="module")
def retriever(tmp_path_factory):
    # Build a fresh database in a temporary folder, so an old one can't affect the test.
    return get_retriever(db_folder=tmp_path_factory.mktemp("chroma"))


def test_search_finds_a_review_from_the_asked_city(retriever):
    results = retriever.invoke("Which barber shop in Maastricht speaks French?")
    cities = [document.metadata["city"] for document in results]
    assert "Maastricht" in cities


def test_search_finds_kids_haircuts(retriever):
    results = retriever.invoke("Where can I take my child for a kids haircut?")
    services = [document.metadata["service"] for document in results]
    assert "Kids cut" in services


def test_llm_writes_an_answer(retriever):
    # temperature=0 makes the answer less random. num_predict caps the length.
    llm = OllamaLLM(model=LLM_MODEL, temperature=0, num_predict=150)
    chain = build_chain(llm)
    answer = answer_question("Which barber in Zwolle is good with curly hair?", retriever, chain)
    assert answer.strip() != ""
