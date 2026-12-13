"""Step 3: ask questions about barber shops and get answers from a local LLM.

For every question:
1. the retriever finds the 5 reviews that are closest to the question
2. we put those reviews and the question into a prompt
3. the LLM (llama3.2 through Ollama) writes the answer

Run it with:  python main.py
"""

import os

from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import OllamaLLM

from vector import get_retriever

# Pick another LLM with an environment variable, for example:
#   LLM_MODEL=llama3.2:1b python main.py
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2")

TEMPLATE = """You help people find a good barber shop in the Netherlands.
Answer the question using only the reviews below.
When you recommend a shop, give its name and city.
If the reviews don't answer the question, say that you don't know.

Reviews:
{reviews}

Question: {question}
"""

PROMPT = ChatPromptTemplate.from_template(TEMPLATE)


def format_reviews(documents):
    """Turn the found reviews into plain text, one review per line."""
    lines = []
    for document in documents:
        lines.append("- " + document.page_content)
    return "\n".join(lines)


def build_chain(llm):
    """Connect the prompt to the LLM. The | sign means: send the output on to the next step."""
    return PROMPT | llm


def answer_question(question, retriever, chain):
    """Find matching reviews, then let the LLM answer using those reviews."""
    documents = retriever.invoke(question)
    reviews_text = format_reviews(documents)
    return chain.invoke({"reviews": reviews_text, "question": question})


def main():
    print("Loading the reviews (the first run takes a minute)...")
    retriever = get_retriever()
    chain = build_chain(OllamaLLM(model=LLM_MODEL))

    print("Ask anything about barber shops in the Netherlands. Type q to quit.")
    while True:
        question = input("\nYour question: ").strip()
        if question.lower() == "q":
            break
        if question == "":
            continue
        print()
        print(answer_question(question, retriever, chain))


if __name__ == "__main__":
    main()
