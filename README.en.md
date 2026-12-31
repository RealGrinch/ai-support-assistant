# AI Support Assistant — answers from company documents

[Русский](README.md) · **English**

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![CI](https://github.com/RealGrinch/ai-support-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/RealGrinch/ai-support-assistant/actions/workflows/ci.yml)

Demo project with sample data. I can adapt it to your workflow.

The assistant answers customer questions from uploaded company documents in Telegram and through an HTTP API for a website widget. If the documents do not contain the answer, it offers to hand the question to a manager.

```mermaid
flowchart LR
    KB[(documents)] --> ING[ingest] --> VS[(index)]
    TG[Telegram] --> AG[agent]
    API[POST /ask] --> AG
    AG --> VS
    AG --> LLM[LLM]
    AG --> DB[(SQLite)]
```

## Who it is for

Shops and service companies that need to answer routine questions about delivery, payment, returns and warranty without waiting for a manager. The customer gets an answer with a source citation; a harder case becomes a ticket for a person.

The sample knowledge base belongs to the fictional shop **Cedar Lane Goods** («Кедровая Лавка»). Names, addresses, prices and policies in `examples/kb` are invented.

## Features

- Ingest Markdown, TXT, PDF (`pypdf`) and DOCX (`python-docx`); chunking with overlap; each chunk keeps `source` and `page`.
- Local multilingual FastEmbed embeddings; ChromaDB, FAISS (optional extra) or in-memory store.
- LLM by config: OpenAI-compatible endpoint (OpenAI, Ollama, LM Studio, vLLM), GigaChat, YandexGPT.
- Answer in the question language (Russian or English), with source citations.
- Confidence threshold: if retrieval finds no support in the documents, the assistant refuses and offers a manager.
- Tools `search_knowledge_base` and `create_ticket`.
- Telegram bot on aiogram 3: `/start`, free text, **Helpful** / **Not helpful**, **Call a manager**; admin `/reindex`, `/stats`, `/export`.
- FastAPI `POST /ask` and `GET /health`; SQLite for dialogs, tickets and feedback; Docker.
- Tests with a fake LLM and fake embeddings: no network and no model downloads.

## Quick start

Python 3.11 or newer. Answers need a reachable LLM; `.env.example` points at local Ollama by default.

```bash
git clone https://github.com/RealGrinch/ai-support-assistant.git
cd ai-support-assistant
python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows
.venv\Scripts\activate
pip install -e .
cp .env.example .env
```

On Windows, use `copy .env.example .env` instead of `cp`.

Index the sample knowledge base (the first run downloads the local embedding model). If the index is empty, the API and the bot ingest the folder on startup:

```bash
support-assistant ingest
```

Ollama: install [Ollama](https://ollama.com), run `ollama pull llama3.1`, keep `LLM_PROVIDER=openai` and `OPENAI_BASE_URL=http://localhost:11434/v1`. Then:

```bash
support-assistant api
support-assistant bot
```

Set `TELEGRAM_BOT_TOKEN` to run the bot. API: [http://localhost:8000](http://localhost:8000), health check `GET /health`.

### Docker

```bash
cp .env.example .env
# From the container, reach host Ollama at OPENAI_BASE_URL=http://host.docker.internal:11434/v1
docker compose up --build
```

The `bot` service needs a token.

### Development and tests

```bash
pip install -e ".[dev]"
ruff check src tests
pytest -q
```

CI runs ruff and pytest on Python 3.11 and 3.12.

## Usage example

Telegram: `/start` greets the user; free text returns a grounded answer with rating and manager buttons; **Call a manager** creates a ticket and notifies `TELEGRAM_ADMIN_IDS`; an admin can run `/reindex`, `/stats`, `/export`.

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "How long does city delivery take?", "session_id": "web-42"}'
```

Response fields: `answer`, `language`, `refused`, `offer_handoff`, `sources`, `ticket_id`, `session_id`, `confidence`. The request may include optional `language`.

## Configuration

Variables are listed in `.env.example`. Common ones: `KB_DIR`, `LLM_PROVIDER`, `VECTOR_STORE`, `CHUNK_SIZE`, `CHUNK_OVERLAP`, `RETRIEVAL_TOP_K`, `CONFIDENCE_THRESHOLD`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ADMIN_IDS`.

| `LLM_PROVIDER` | Typical use | Required settings |
| --- | --- | --- |
| `openai` | OpenAI, Ollama, LM Studio, vLLM | `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL` |
| `gigachat` | GigaChat | `GIGACHAT_CREDENTIALS`, `GIGACHAT_SCOPE`, `GIGACHAT_MODEL` |
| `yandexgpt` | YandexGPT | `YANDEX_API_KEY`, `YANDEX_FOLDER_ID`, `YANDEX_MODEL` |

Ollama: `http://localhost:11434/v1`, key `ollama`, model `llama3.1`. LM Studio: `http://localhost:1234/v1`. vLLM: `http://localhost:8000/v1`.

GigaChat uses OAuth at `https://ngw.devices.sberbank.ru:9443/api/v2/oauth` and chat completions at `https://api.giga.chat`. If certificate verification fails, install the root certificate of the Russian Ministry of Digital Development (НУЦ Минцифры) into the system trust store and keep SSL verification enabled (`GIGACHAT_VERIFY_SSL=true`).

For FAISS: `pip install -e ".[faiss]"` and `VECTOR_STORE=faiss`. Put your `.md`, `.txt`, `.pdf` and `.docx` files in a folder, set `KB_DIR`, then run `support-assistant ingest` or `/reindex`. PDF pages become citation page numbers; DOCX files are split by text length or by a `---PAGE---` paragraph.

## Contacts

**Anton Rogachev (Grinch)** · Hire me: [Telegram @The_RealGrinch](https://t.me/The_RealGrinch) · [Email](mailto:antoxa.rogachev@gmail.com)
