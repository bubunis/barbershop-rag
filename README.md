# Barber shop finder: a local AI agent with RAG and MCP

Ask questions about barber shops across the Netherlands and get answers from an LLM that runs on your own Mac. Nothing is sent to an online AI service.

The data is made up. Every shop, review and price in `data/barbershop_reviews.csv` is dummy data: 60 reviews of 40 shops in all 12 provinces. If a name matches a real shop, that's a coincidence.

## What this project is for

It's a small, complete example of how the parts of a local AI agent fit together, with code that is short enough to read in one sitting:

- RAG (retrieval-augmented generation): reviews are turned into vectors with an embedding model and searched by meaning in a Chroma database
- an MCP server, built with `MCPServer` from the MCP Python SDK, that offers the data as tools
- an agent that decides which tool to call, calls it through MCP, and answers from the result
- tests that prove the agent really gets its data from the MCP server, and that run without any model installed
- checks that run before code reaches GitHub: linters, security scans (SAST), a dependency audit and a container image scan

## Contents

- [How it works](#how-it-works)
- [Run it on your Mac](#run-it-on-your-mac)
- [Questions to try](#questions-to-try)
- [If something goes wrong](#if-something-goes-wrong)
- [Tests](#tests)
- [Checks before every push](#checks-before-every-push)
- [Running it on GitHub](#running-it-on-github)
- [Running the Docker image](#running-the-docker-image)
- [Known vulnerabilities we accept](#known-vulnerabilities-we-accept)
- [Using the MCP server from another MCP client](#using-the-mcp-server-from-another-mcp-client)
- [Changing things](#changing-things)

## How it works

The agent doesn't read the reviews itself. It starts an MCP server and uses that server's tools. MCP (Model Context Protocol) is a standard way for an AI agent to find and call tools, so other MCP clients can use the same server.

The server has two tools:

- `search_reviews` does RAG: it finds the reviews closest in meaning to a question, using embeddings and the Chroma vector database.
- `list_shops` lists shops with their average rating, filtered by city or province. A meaning-based search can't answer "best rated shop in Noord-Brabant", because it only returns a handful of similar reviews. This tool counts all of them.

For each question, the LLM decides which tool to call and with what input, reads the result, and writes the answer. It can call more than one tool before it answers.

```
your question
     |
     v
agent (main.py, llama3.2)  --  picks a tool
     |
     |  MCP, over stdin/stdout
     v
MCP server (mcp_server.py)
     |-- search_reviews  ->  Chroma search  ->  closest reviews
     |-- list_shops      ->  the CSV        ->  shops and average ratings
     |
     v
agent reads the result  ->  answer
```

The Python code is in five files, each one building on the one before:

| File | What it does |
|---|---|
| `reviews.py` | Reads the CSV and turns each row into a LangChain `Document` |
| `vector.py` | Embeds the reviews with Ollama and saves them in a Chroma database (`chroma_db/`) |
| `mcp_server.py` | The MCP server. Each function with `@server.tool()` above it becomes a tool |
| `mcp_client.py` | Starts the MCP server and turns its tools into LangChain tools for the agent |
| `main.py` | The agent: llama3.2 plus the tools from the MCP server, and the chat loop |

### What happens when you ask a question

This is the real conversation inside the agent for "Which barber in Den Haag is best?" (taken from the test in `tests/test_main.py`, shortened):

```
HumanMessage   Which barber in Den Haag is best?
AIMessage      tool_calls=[list_shops(city="Den Haag")]
ToolMessage    {"shop_name":"Barbier Hofkwartier","city":"Den Haag","average_rating":4,"number_of_reviews":2,...}
               {"shop_name":"Kapper Scheveningen Haven","city":"Den Haag","average_rating":4,"number_of_reviews":1,...}
AIMessage      Try Barbier Hofkwartier in Den Haag.
```

1. The LLM doesn't answer straight away. It asks for the `list_shops` tool with `city="Den Haag"`.
2. The agent sends that call through `mcp_client.py` to the MCP server.
3. The server reads the CSV, averages the ratings, and sends the shops back as JSON, one line per shop.
4. The agent adds the result to the conversation as a `ToolMessage` and asks the LLM again.
5. Now the LLM has the data, so it writes the answer.

### How the decorators work

`server = MCPServer(...)` in `mcp_server.py` creates the server object. `tool()` is a method of that object, defined in the MCP SDK. `@server.tool()` above a function registers that function as a tool: the function name becomes the tool name, the docstring becomes the description the LLM reads, and the type hints become the input schema. It's the same as writing `server.add_tool(list_shops)` after the function.

### Why there's a mcp_client.py

The LangChain MCP adapters package only supports version 1 of the MCP Python SDK, and `MCPServer` is in version 2. So `mcp_client.py` does the conversion itself, in about 30 lines.

### Other files

| File | What it's for |
|---|---|
| `data/barbershop_reviews.csv` | The dummy reviews |
| `tests/` | The tests, see [Tests](#tests) |
| `pyproject.toml` | The packages the project needs, and settings for Ruff, Bandit and pytest |
| `uv.lock` | The exact version of every package, so every machine installs the same |
| `.pre-commit-config.yaml` | The checks that run before a commit and before a push |
| `scripts/audit-dependencies.sh` | Checks every locked package for known vulnerabilities |
| `.github/` | The GitHub Actions workflows and Dependabot settings |
| `Dockerfile`, `.dockerignore`, `.trivyignore` | The container image and its scan settings |

## Run it on your Mac

You need a Mac with [Homebrew](https://brew.sh), Git, about 3 GB of free disk space for the models, and preferably 8 GB of memory or more.

1. Install Ollama and start it. Ollama runs the models on your Mac.

   ```
   brew install ollama
   brew services start ollama
   ```

   You can also download the Ollama app from [ollama.com/download](https://ollama.com/download) and open it.

2. Download the two models (about 2.7 GB together). `llama3.2` writes the answers, `mxbai-embed-large` turns text into vectors for the search.

   ```
   ollama pull llama3.2
   ollama pull mxbai-embed-large
   ```

3. Get the code:

   ```
   git clone https://github.com/bubunis/barbershop-rag.git
   cd barbershop-rag
   ```

4. Install [uv](https://docs.astral.sh/uv/), then let it install Python 3.12 and the packages:

   ```
   brew install uv
   uv sync
   ```

   `uv sync` reads `uv.lock`, which pins the exact version of all 129 packages, so your Mac, GitHub and the Docker image all run the same versions. It downloads Python 3.12 if your Mac doesn't have it. There's no virtual environment to activate: `uv run` always uses the right one.

5. Check that everything is in place:

   ```
   uv run pytest
   ```

   With Ollama running, all 36 tests run. Without Ollama, 33 pass and 3 are skipped.

6. Start the agent:

   ```
   uv run main.py
   ```

   You'll see:

   ```
   Starting the MCP server and loading the reviews (the first run takes a minute)...
   Ask anything about barber shops in the Netherlands. Type q to quit.

   Your question:
   ```

   The agent starts the MCP server by itself, so there's nothing else to start. The first search embeds the 60 reviews and saves them in `chroma_db/`. Later runs reuse that folder. The answers come from the LLM, so the wording changes from run to run. Type `q` to quit.

If you're going to change the code, also turn on the git hooks. They need Go for one of the checks:

```
brew install go
uv run pre-commit install
```

## Questions to try

- Which shops in Noord-Brabant have the best rating?
- Where can I get a good skin fade in Rotterdam?
- Which barber in Den Haag speaks English?
- I have curly hair and live near Zwolle. Where should I go?
- Is there a barber that's open on Sunday?
- Which shops give a discount to students or people over 65?
- Where can I take a nervous child for a haircut in Limburg?
- Which barbers only take cash?

The first question needs `list_shops`, the others need `search_reviews`.

## If something goes wrong

- A long error that ends in `httpcore.ConnectError: All connection attempts failed`: Ollama isn't running. Start it with `brew services start ollama` (or open the Ollama app), and check with `ollama list`.
- An error saying a model isn't found: download it with `ollama pull llama3.2` or `ollama pull mxbai-embed-large`.
- `uv: command not found`: run `brew install uv`.
- Answers don't reflect your changes to the CSV: delete the old database with `rm -rf chroma_db`. It's rebuilt on the next search.
- Answers are slow: the first search embeds all reviews, later ones are faster. `LLM_MODEL=llama3.2:1b uv run main.py` uses a smaller, faster model, but it's worse at picking tools.

## Tests

Run all tests:

```
uv run pytest -v
```

Only the fast tests: `uv run pytest -m "not ollama"`. Only the Ollama tests: `uv run pytest -m ollama`.

### How the tests are set up

- The settings are in `pyproject.toml` under `[tool.pytest.ini_options]`: the project folder goes on the import path, the tests live in `tests/`, and there's one marker, `ollama`.
- Most tests use fakes, so they need no model and run in seconds. Tests marked `ollama` use the real models and skip themselves when Ollama isn't running.
- The MCP client is async. Each test wraps its async code in `asyncio.run(...)`, so no extra pytest plugin is needed.
- The pre-push git hook runs the fast tests. On GitHub, the `checks` job runs the same hook, and the `ollama-tests` job runs the Ollama tests against a real Ollama container.

| Test file | What it checks | Needs Ollama? |
|---|---|---|
| `tests/test_data.py` | The CSV: all 12 provinces present, ratings from 1 to 5, realistic prices, valid dates, no empty fields | No |
| `tests/test_reviews.py` | CSV rows become Documents with the right text, metadata and ids | No |
| `tests/test_vector.py` | Reviews get stored in Chroma, a second run reuses them, search returns the right number of results | No (uses fake embeddings) |
| `tests/test_mcp_server.py` | Both tools, called through a real MCP client: filters, average ratings, sort order, the 10-review limit, errors on bad input | No (uses fake embeddings) |
| `tests/test_mcp_client.py` | MCP tools become LangChain tools, calls reach the server, errors go back to the agent, the server starts as its own process, the Ollama settings reach it | No |
| `tests/test_main.py` | The agent calls an MCP tool and gets the server's data back | No (uses a fake LLM) |
| `tests/test_with_ollama.py` | Real search, and a real answer from the agent through the MCP server | Yes, skipped when Ollama isn't running |

### How the tests prove the agent uses the MCP server

The tests work in three layers:

1. `test_mcp_server.py` tests the server on its own. `Client(mcp_server.server)` connects to it inside the test process, but the messages are real MCP messages (list the tools, call a tool).
2. `test_mcp_client.py` tests the bridge. One test starts `mcp_server.py` as a separate process and talks to it over stdin/stdout, exactly like `main.py` does.
3. `test_main.py` tests the whole chain: agent, bridge, MCP server and the result coming back. Only the LLM is fake.

The key test is `test_agent_calls_the_mcp_tool_and_gets_the_result`. Its fake LLM only ever sends `{"city": "Den Haag"}`. The shop names, ratings and review counts exist only in the CSV, and only the MCP server reads the CSV. The test checks that the agent's `ToolMessage` came from `list_shops` and contains "Barbier Hofkwartier", so the data must have gone through the server and back. If you break `mcp_client.py` so it drops the server's answer, this test fails.

### The fake LLM

`tests/test_main.py` uses a scripted chat model instead of llama3.2 (shortened here):

```python
class FakeChatModel(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


def fake_llm():
    return FakeChatModel(
        messages=iter(
            [
                AIMessage(
                    content="",
                    tool_calls=[{"name": "list_shops", "args": {"city": "Den Haag"}, "id": "1"}],
                ),
                AIMessage(content="Try Barbier Hofkwartier in Den Haag."),
            ]
        )
    )
```

- `GenericFakeChatModel` comes with LangChain for tests. Each time the agent calls it, it returns the next message from the list.
- `create_agent` calls `bind_tools` to tell a model which tools exist. The plain fake model doesn't support that and raises `NotImplementedError`, so `FakeChatModel` returns itself: tools accepted, but ignored.
- The first reply asks for a tool call, in the same shape a real llama3.2 uses. The agent runs the tool through MCP and adds the result. The second reply is plain text, so the agent treats it as the final answer and stops.
- There are exactly two replies. If the agent asked a third time, the list would be empty and the test would fail, so an agent that keeps calling tools can't hang the test.
- `fake_llm()` builds a new model for every test, because a list iterator can only be read once.

### How the data comes back

1. `list_shops` returns a list of Python dicts.
2. `MCPServer` sends it in two forms: `content`, a list of text blocks with one JSON line per shop, and `structured_content`, the same data as `{"result": [...]}`, matching the output schema.
3. `mcp_client.py` joins the text blocks into one string. If the server reports an error, the agent gets the error text instead of a crash, so it can try again.
4. LangChain wraps that string in a `ToolMessage`, and the LLM reads it to write the answer.

### What the tests don't cover

`test_with_ollama.py` runs the real agent with llama3.2 but only checks that an answer comes back. It doesn't check that the real model chose to call a tool. Small models, like the `llama3.2:1b` used in CI, don't always call tools, so such a check would sometimes fail.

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

The image holds the app and the MCP server, not Ollama. On a Mac, run Ollama as usual (step 1 above) and point the container at it:

```
docker run -it --rm -e OLLAMA_HOST=http://host.docker.internal:11434 ghcr.io/bubunis/barbershop-rag:latest
```

If `docker pull` says the image is denied, the package is still private. Make it public under the repository's Packages section, or run `docker login ghcr.io` first.

## Known vulnerabilities we accept

pip-audit and Trivy report vulnerabilities in `chromadb` and `orjson` that have no fixed version yet. They are ignored on purpose, with the reasons written next to them in `.pre-commit-config.yaml` and `.trivyignore`:

- The four `chromadb` CVEs affect Chroma running as an HTTP server with authentication. This app runs Chroma inside the Python process and starts no server.
- The four `orjson` CVEs need an attacker to control the JSON being read or written. This app only reads its own CSV file.

When a fixed version comes out, Dependabot opens a pull request. After merging it, delete those IDs from both files.

## Using the MCP server from another MCP client

Any MCP client that can start a server over stdio can use the same tools, for example to try them in Claude or in the MCP Inspector. Give it this command, with your own path:

```
uv run --directory /path/to/barbershop-rag mcp_server.py
```

Started on its own, the server waits silently for a client on stdin/stdout, so it looks like nothing is happening.

## Changing things

- Use other models: `LLM_MODEL=llama3.2:1b uv run main.py` (the LLM must support tool calling), or `EMBED_MODEL=nomic-embed-text uv run main.py` (pull the model with `ollama pull` first). Each embedding model gets its own folder inside `chroma_db/`.
- After editing the CSV, delete the database so the reviews are embedded again: `rm -rf chroma_db`.
- The LLM picks how many reviews `search_reviews` returns (5 unless it asks for more, never more than 10). The limit is `MAX_REVIEWS` in `mcp_server.py`.
- To change how the LLM answers or picks tools, edit `SYSTEM_PROMPT` in `main.py`.
- To add a tool, write a function in `mcp_server.py` with `@server.tool()` above it, and a docstring that says when to use it. The agent picks it up the next time it starts.
- To add a package: `uv add <name>`. This updates `pyproject.toml` and `uv.lock` together.
- To update the versions of the pre-commit tools: `uv run pre-commit autoupdate`.
