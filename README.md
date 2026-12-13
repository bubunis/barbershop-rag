# Barber shop finder: a local AI agent with RAG

Ask questions about barber shops across the Netherlands and get answers from an LLM that runs on your own Mac. Nothing is sent to an online AI service.

This project follows the same idea as [techwithtim/LocalAIAgentWithRAG](https://github.com/techwithtim/LocalAIAgentWithRAG), which answers questions about a pizza restaurant. Here the data is 60 reviews of barber shops in all 12 Dutch provinces.

The data is made up. Every shop, review and price in `data/barbershop_reviews.csv` is dummy data. If a name matches a real shop, that's a coincidence.

## How it works

RAG stands for retrieval-augmented generation. Before the LLM answers, the program looks up the reviews that best match the question and puts them in the prompt. The LLM then answers from those reviews instead of from whatever it picked up in training.

| File | What it does |
|---|---|
| `reviews.py` | Reads the CSV and turns each row into a LangChain `Document` |
| `vector.py` | Embeds the reviews with Ollama and saves them in a Chroma database (`chroma_db/`) |
| `main.py` | Asks for a question, finds the 5 closest reviews and sends both to the LLM |

```
your question
     |
     v
Chroma search  ->  5 matching reviews
     |
     v
prompt (reviews + question)  ->  llama3.2  ->  answer
```

Differences from the original project:

- Barber shops across the Netherlands instead of one pizza restaurant
- The code is split into small functions so each part can be tested
- Python's built-in `csv` module replaces pandas
- The database gets filled when it is empty, not when the folder is missing, so a first run that crashes halfway doesn't leave an empty database behind
- Model names can be changed with environment variables
- pytest tests and a GitHub Actions workflow

## Set up on a Mac

1. Install Ollama. Download it from [ollama.com/download](https://ollama.com/download), or use Homebrew:

   ```
   brew install ollama
   brew services start ollama
   ```

2. Download the two models (about 2.7 GB together):

   ```
   ollama pull llama3.2
   ollama pull mxbai-embed-large
   ```

3. Create a virtual environment and install the Python packages:

   ```
   cd barbershop-rag
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

4. Start the agent:

   ```
   python main.py
   ```

The first run embeds the 60 reviews and saves them in `chroma_db/`. Later runs reuse that folder. Type `q` to quit.

## Questions to try

- Where can I get a good skin fade in Rotterdam?
- Which barber in Den Haag speaks English?
- I have curly hair and live near Zwolle. Where should I go?
- Is there a barber that's open on Sunday?
- Which shops give a discount to students or people over 65?
- Where can I take a nervous child for a haircut in Limburg?
- Which barbers only take cash?

## Tests

Run all tests:

```
pytest -v
```

| Test file | What it checks | Needs Ollama? |
|---|---|---|
| `tests/test_data.py` | The CSV: all 12 provinces present, ratings from 1 to 5, realistic prices, valid dates, no empty fields | No |
| `tests/test_reviews.py` | CSV rows become Documents with the right text, metadata and ids | No |
| `tests/test_vector.py` | Reviews get stored in Chroma, a second run reuses them, search returns the right number of results | No (uses fake embeddings) |
| `tests/test_main.py` | The prompt, and that the LLM receives the found reviews | No (uses a fake retriever and a fake LLM) |
| `tests/test_with_ollama.py` | Real search and a real answer from the models | Yes, skipped when Ollama isn't running |

Only the fast tests:

```
pytest -m "not ollama"
```

Only the Ollama tests:

```
pytest -m ollama
```

## Running it on GitHub

The workflow in `.github/workflows/tests.yml` runs on every push and pull request. You can also start it by hand with the "Run workflow" button on the Actions tab. It has two jobs:

1. `unit-tests` installs the packages and runs the tests that don't need Ollama.
2. `ollama-tests` runs after that. It installs Ollama on the GitHub runner, downloads `llama3.2:1b` and `mxbai-embed-large`, and runs the end-to-end tests. It uses the smaller 1b model because the runner has no GPU.

To put the project on GitHub, create an empty repository called `barbershop-rag` on github.com, then run this in the project folder (with your own GitHub user name):

```
git init
git add .
git commit -m "Barber shop RAG agent"
git branch -M main
git remote add origin https://github.com/YOUR-USER-NAME/barbershop-rag.git
git push -u origin main
```

## Changing things

- Use other models: `LLM_MODEL=llama3.2:1b python main.py`, or `EMBED_MODEL=nomic-embed-text python main.py` (pull the model with `ollama pull` first). Each embedding model gets its own folder inside `chroma_db/`.
- After editing the CSV, delete the database so the reviews are embedded again: `rm -rf chroma_db`.
- To send more or fewer reviews to the LLM, change `NUMBER_OF_REVIEWS` in `vector.py`.
- To change how the LLM answers, edit `TEMPLATE` in `main.py`.
