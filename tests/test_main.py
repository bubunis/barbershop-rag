"""Tests for main.py, without Ollama.

We swap the real retriever and the real LLM for small fakes, so these tests
run in a second and give the same result every time.
"""

from langchain_core.documents import Document
from langchain_core.language_models import FakeListLLM
from langchain_core.runnables import RunnableLambda

from main import PROMPT, answer_question, build_chain, format_reviews

REVIEW_A = Document(page_content="Barbier A in Delft. Great fade.")
REVIEW_B = Document(page_content="Barbier B in Leiden. Long wait.")


class FakeRetriever:
    """Pretends to search, but always returns the reviews we gave it."""

    def __init__(self, documents):
        self.documents = documents

    def invoke(self, question):
        return self.documents


def test_format_reviews_puts_each_review_on_its_own_line():
    text = format_reviews([REVIEW_A, REVIEW_B])
    assert text == "- Barbier A in Delft. Great fade.\n- Barbier B in Leiden. Long wait."


def test_format_reviews_with_no_reviews_is_empty():
    assert format_reviews([]) == ""


def test_prompt_contains_the_reviews_and_the_question():
    text = PROMPT.format(reviews="- some review", question="Any barber in Goes?")
    assert "- some review" in text
    assert "Any barber in Goes?" in text


def test_answer_comes_from_the_llm():
    fake_llm = FakeListLLM(responses=["Go to Barbier A in Delft."])
    chain = build_chain(fake_llm)
    answer = answer_question("Where for a fade?", FakeRetriever([REVIEW_A]), chain)
    assert answer == "Go to Barbier A in Delft."


def test_llm_receives_the_found_reviews():
    # This fake LLM answers with the prompt it got, so we can read what it was sent.
    echo_llm = RunnableLambda(lambda prompt: prompt.to_string())
    chain = build_chain(echo_llm)
    prompt_sent = answer_question("Where for a fade?", FakeRetriever([REVIEW_A, REVIEW_B]), chain)
    assert "Barbier A in Delft" in prompt_sent
    assert "Barbier B in Leiden" in prompt_sent
    assert "Where for a fade?" in prompt_sent
