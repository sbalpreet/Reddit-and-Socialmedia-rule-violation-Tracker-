# Reddit AI Moderation System

A Flask-based backend that flags Reddit comments which likely violate a set of moderation rules. It pulls comments from Reddit through PRAW, embeds a list of moderation rules (loaded from a bundled `Key Global Rules.docx`, plus any custom rules supplied per-request) into a local [ChromaDB](https://www.trychroma.com/) vector store using `sentence-transformers/all-MiniLM-L6-v2` embeddings, and flags a comment when its semantic similarity to a rule crosses a configurable threshold. If a Groq API key is configured, it also asks a Groq-hosted LLaMA 3 model (via LangChain) to generate a short natural-language explanation of why a flagged comment violates the matched rule. Everything is exposed through a small Flask REST API rather than a UI.

**Project status: early-stage / work in progress.** This is a small, single-commit prototype (~38KB) rather than a finished, deployed product — there is no test suite, no CI, and no live demo. A couple of code paths have not been exercised end-to-end yet (see *Known issues* below), so expect to do some debugging before it runs cleanly.

## What it actually does

- `reddit_client.py` — wraps PRAW to fetch live comments from a subreddit, pull comments from a specific post URL, or stream comments in real time.
- `rule_embedder.py` — reads moderation rules from `Key Global Rules.docx` (or a `.txt` file), splits/embeds them, and stores them in two Chroma collections (`global_rules` and `custom_rules`); supports adding ad-hoc custom rules from a request.
- `main.py` (`ViolationDetector`) — runs similarity search for a comment against both rule collections, flags matches above `SIMILARITY_THRESHOLD` (default `0.6`), and optionally generates an explanation with `ChatGroq` (`llama3-8b-8192`) through LangChain.
- `app.py` — Flask API exposing:
  - `GET /` and `GET /api/health` — health checks
  - `POST /api/analyze/comment` — analyze one comment
  - `POST /api/analyze/batch` — analyze a list of comments
  - `POST /api/reddit/analyze` — fetch and analyze comments from a subreddit
  - `GET /api/reddit/comments` — fetch live comments from a subreddit
  - `POST /api/rules/custom` — add custom rules for the session
  - `POST /api/reddit/monitor/start` — start a background thread streaming/analyzing a subreddit in real time
  - `GET /api/config` — return current configuration

## Tech stack

- **Language:** Python 3
- **Web framework:** Flask, Flask-CORS
- **Reddit API:** PRAW
- **LLM / orchestration:** LangChain (`langchain-core`, `langchain-groq`, `langchain-chroma`, `langchain-huggingface`), Groq API (`llama3-8b-8192`)
- **Embeddings / vector store:** `sentence-transformers` (`all-MiniLM-L6-v2`), ChromaDB
- **Misc:** `python-docx` (reads the rules document), `python-dotenv` (loads `.env`)

## Setup

1. Clone the repo and create a virtual environment:
   ```bash
   python -m venv venv
   venv\Scripts\activate      # Windows
   source venv/bin/activate   # macOS/Linux
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create a `.env` file in the project root with:
   ```
   REDDIT_CLIENT_ID=your_reddit_app_client_id
   CLIENT_SECRET=your_reddit_app_client_secret
   REDDIT_USER_AGENT=your_user_agent_string
   GROQ_API_KEY=your_groq_api_key   # optional — LLM explanations are disabled without it
   ```
   Get Reddit API credentials from https://www.reddit.com/prefs/apps and a Groq key from https://console.groq.com/.
4. Make sure `Key Global Rules.docx` is present in the project root (it is included in this repo) — each non-empty paragraph is treated as one moderation rule.
5. Run the API:
   ```bash
   python app.py
   ```
   The Flask dev server starts on `http://localhost:5000` (`debug=True`).

## Known issues

- `reddit_client.py` instantiates the Reddit client as `praw.reddit(...)`; PRAW's class is `praw.Reddit` (capital R), so this currently raises an `AttributeError` at startup once real credentials are supplied.
- `main.py`'s `ViolationDetector.__init__` calls `self._create_explanation_chain()`, but the method is defined as `create_explanation_chain` (no leading underscore), so the Groq explanation path will fail if a `GROQ_API_KEY` is set.
- No automated tests, no `requirements.txt` history (one was reconstructed for this README from the actual imports), and no deployment/CI configuration.

## Repository notes

- `chroma_db/` (the local vector store) and `__pycache__/` were previously committed to git; they are now covered by `.gitignore` — remove them from tracking with `git rm -r --cached chroma_db __pycache__` if you want them out of future commits.
- No secrets are present in git history — the single existing commit was made after removing the local `.env` file.
