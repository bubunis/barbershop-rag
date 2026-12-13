# Barber shop finder: a local AI agent with RAG

Ask questions about barber shops across the Netherlands and get answers from an LLM that runs on your own Mac. Nothing is sent to an online AI service.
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
- Tests, linters, security scans and a Docker image, all checked before code reaches GitHub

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

3. Install [uv](https://docs.astral.sh/uv/), then install Python 3.12 and the packages, and turn on the git hooks:

   ```
   brew install uv
   cd barbershop-rag
   uv sync
   uv run pre-commit install
   ```

   `uv sync` reads `uv.lock`, which pins the exact version of all 113 packages, so your Mac, GitHub and the Docker image all run the same versions. There's no virtual environment to activate: `uv run` uses the right one.

4. Start the agent:

   ```
   uv run main.py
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
uv run pytest -v
```

| Test file | What it checks | Needs Ollama? |
|---|---|---|
| `tests/test_data.py` | The CSV: all 12 provinces present, ratings from 1 to 5, realistic prices, valid dates, no empty fields | No |
| `tests/test_reviews.py` | CSV rows become Documents with the right text, metadata and ids | No |
| `tests/test_vector.py` | Reviews get stored in Chroma, a second run reuses them, search returns the right number of results | No (uses fake embeddings) |
| `tests/test_main.py` | The prompt, and that the LLM receives the found reviews | No (uses a fake retriever and a fake LLM) |
| `tests/test_with_ollama.py` | Real search and a real answer from the models | Yes, skipped when Ollama isn't running |

Only the fast tests: `uv run pytest -m "not ollama"`. Only the Ollama tests: `uv run pytest -m ollama`.

## Checks before every push

`uv run pre-commit install` adds two git hooks. Every `git commit` runs the fast checks on the files you changed. Every `git push` runs everything, and a failure stops the push. The settings live in `.pre-commit-config.yaml`.

| Tool | What it checks | Runs on |
|---|---|---|
| pre-commit-hooks | Trailing spaces, broken YAML/TOML, big files, merge conflict markers, private keys | commit and push |
| Ruff | Python bugs, style, import order and formatting | commit and push |
| Bandit | Insecure Python code (SAST) | commit and push |
| gitleaks | API keys and passwords in the code | commit (staged files), push (whole history) |
| actionlint | Mistakes in the GitHub workflow files, including the shell scripts in them | commit and push |
| zizmor | Security problems in the GitHub workflow files | commit and push |
| hadolint | Dockerfile best practices | commit and push |
| shellcheck | Mistakes in shell scripts (`scripts/`) | commit and push |
| uv-lock | `uv.lock` still matches `pyproject.toml` | commit and push |
| pip-audit | Known vulnerabilities in every package pinned in `uv.lock` | push |
| pytest | The unit tests | push |

Run all of it by hand:

```
uv run pre-commit run --all-files --hook-stage pre-push
```

GitHub Actions runs that same command, so a push that passes on your Mac also passes the first CI job. The first run on a new machine takes a few minutes while pre-commit installs the tools. gitleaks is built from source, so pre-commit needs Go (`brew install go`).

## Running it on GitHub

Three files in `.github/` control what happens on GitHub.

`workflows/ci.yml` runs on every push to `main` and on every pull request, in three jobs. Each job starts only when the one before it passed:

1. `checks` runs the pre-push checks from the table above.
2. `ollama-tests` starts Ollama as a container, downloads `llama3.2:1b` and `mxbai-embed-large`, and runs the end-to-end tests. It uses the smaller 1b model because the runner has no GPU.
3. `docker` builds the image and scans it with Trivy. HIGH or CRITICAL vulnerabilities with a fix available fail the job. On `main` only, the image is then pushed to `ghcr.io/bubunis/barbershop-rag` with the tags `latest` and `sha-<commit>`.

`workflows/codeql.yml` runs CodeQL, GitHub's own SAST tool, on the Python code and the workflow files. Results show up on the Security tab.

`dependabot.yml` opens a pull request when a package in `uv.lock`, an action or one of the Docker images has a new version. It waits 7 days after each release, so a broken or hijacked release is usually spotted by others first.

The workflows follow the usual hardening rules: actions are pinned to a full commit SHA, the token is read-only unless a job needs more, and checkout doesn't leave credentials on disk.

Some settings live on GitHub and not in a file. Under Settings, turn on:

- Branches: a rule for `main` that requires pull requests and requires the `ci` and `codeql` checks to pass
- Code security: Dependabot alerts, secret scanning with push protection, and private vulnerability reporting

## Running the Docker image

The image holds the app, not Ollama. On a Mac, run Ollama as usual (step 1 above) and point the container at it:

```
docker run -it --rm -e OLLAMA_HOST=http://host.docker.internal:11434 ghcr.io/bubunis/barbershop-rag:latest
```

If `docker pull` says the image is denied, the package is still private. Make it public under the repository's Packages section, or run `docker login ghcr.io` first.

## Known vulnerabilities we accept

pip-audit and Trivy report vulnerabilities in `chromadb` and `orjson` that have no fixed version yet. They are ignored on purpose, with the reasons written next to them in `.pre-commit-config.yaml` and `.trivyignore`:

- The four `chromadb` CVEs affect Chroma running as an HTTP server with authentication. This app runs Chroma inside the Python process and starts no server.
- The four `orjson` CVEs need an attacker to control the JSON being read or written. This app only reads its own CSV file.

When a fixed version comes out, Dependabot opens a pull request. After merging it, delete those IDs from both files.

## Changing things

- Use other models: `LLM_MODEL=llama3.2:1b uv run main.py`, or `EMBED_MODEL=nomic-embed-text uv run main.py` (pull the model with `ollama pull` first). Each embedding model gets its own folder inside `chroma_db/`.
- After editing the CSV, delete the database so the reviews are embedded again: `rm -rf chroma_db`.
- To send more or fewer reviews to the LLM, change `NUMBER_OF_REVIEWS` in `vector.py`.
- To change how the LLM answers, edit `TEMPLATE` in `main.py`.
- To add a package: `uv add <name>`. This updates `pyproject.toml` and `uv.lock` together.
- To update the versions of the pre-commit tools: `uv run pre-commit autoupdate`.
