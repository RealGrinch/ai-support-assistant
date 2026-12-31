# Cedar Lane Support Assistant

![CI](https://github.com/TonyGrey13/ai-support-assistant/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

**Demo project.** This repository is a portfolio sample, not a production support desk. It shows how a freelancer can ship a retrieval-augmented generation (RAG) assistant that answers customer questions from company documents and hands the conversation to a human when the documents are not enough.

**Author:** Anton Rogachev, Python developer, available for freelance, contact [antoxa.rogachev@gmail.com](mailto:antoxa.rogachev@gmail.com) or Telegram [https://t.me/The_RealGrinch](https://t.me/The_RealGrinch).

The sample knowledge base belongs to **Cedar Lane Goods** («Кедровая Лавка»), a fictional home-goods shop. Names, addresses, prices and policies are invented.

## Business value

- **24/7 answers.** Customers get delivery, returns, payment and warranty information at night and on weekends, without waiting for a manager.
- **Fewer manager hours.** Repeated FAQ traffic is handled by the assistant. People spend time on exceptions, complaints and sales.
- **Handoff to humans.** When retrieval confidence is low, or the customer asks for a person, the assistant refuses politely, opens a ticket and notifies admin Telegram chats.

## Features

- Ingest Markdown, TXT, PDF (`pypdf`) and DOCX (`python-docx`) from a docs folder.
- Chunking with overlap; every chunk keeps `source` and `page` metadata.
- Local multilingual embeddings by default (FastEmbed, `paraphrase-multilingual-MiniLM-L12-v2`).
- Pluggable vector store: ChromaDB by default, FAISS or in-memory as alternatives.
- LLM provider abstraction selected by config:
  - any OpenAI-compatible endpoint (OpenAI, Ollama, LM Studio, vLLM);
  - GigaChat;
  - YandexGPT.
- Grounded answers in the user's language, with source citations.
- Confidence threshold: if the documents do not support an answer, the assistant refuses and offers a manager.
- Small tool-calling loop: `search_knowledge_base`, `create_ticket`.
- Telegram bot on aiogram 3: `/start`, free-text questions, **Helpful** / **Not helpful**, **Call a manager**, admin `/reindex`, `/stats`, `/export`.
- FastAPI `POST /ask` for a website widget.
- SQLite storage for dialogs, tickets and feedback.
- Docker and docker-compose.
- Tests with a fake LLM and fake embeddings: no network and no model downloads.

## Architecture

```mermaid
flowchart LR
    subgraph Channels
        TG[Telegram bot]
        API[FastAPI POST /ask]
    end

    subgraph Core
        AG[Support agent]
        RET[Retriever]
        TOOLS[Tools: search / ticket]
    end

    subgraph Knowledge
        ING[Ingest + chunking]
        EMB[Embeddings]
        VS[Vector store]
        KB[(docs folder)]
    end

    subgraph Models
        LLM[LLM provider]
        OAI[OpenAI-compatible]
        GIGA[GigaChat]
        YA[YandexGPT]
    end

    DB[(SQLite)]

    KB --> ING --> EMB --> VS
    TG --> AG
    API --> AG
    AG --> RET --> VS
    AG --> TOOLS
    TOOLS --> RET
    TOOLS --> DB
    AG --> LLM
    LLM --> OAI
    LLM --> GIGA
    LLM --> YA
    AG --> DB
```

Package layout under `src/support_assistant`:

| Module | Role |
| --- | --- |
| `ingest` | Read Markdown, TXT, PDF, DOCX |
| `chunking` | Split text with overlap |
| `embeddings` | FastEmbed or hashing fakes |
| `vectorstore` | Chroma, FAISS, memory |
| `retriever` | Top-k search and confidence |
| `llm` | Provider adapters |
| `agent` | Grounded prompt and tool loop |
| `bot` | aiogram 3 interface |
| `api` | FastAPI widget endpoint |
| `storage` | Dialogs, tickets, feedback |

## Supported LLM providers

| `LLM_PROVIDER` | Typical use | Required settings |
| --- | --- | --- |
| `openai` | OpenAI, Ollama, LM Studio, vLLM | `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL` |
| `gigachat` | GigaChat, common for clients in Russia | `GIGACHAT_CREDENTIALS`, `GIGACHAT_SCOPE`, `GIGACHAT_MODEL` |
| `yandexgpt` | YandexGPT / Yandex AI Studio | `YANDEX_API_KEY`, `YANDEX_FOLDER_ID`, `YANDEX_MODEL` |

Ollama example: `OPENAI_BASE_URL=http://localhost:11434/v1`, `OPENAI_API_KEY=ollama`, `OPENAI_MODEL=llama3.1`.

LM Studio example: `OPENAI_BASE_URL=http://localhost:1234/v1`.

vLLM example: `OPENAI_BASE_URL=http://localhost:8000/v1`.

GigaChat uses OAuth at `https://ngw.devices.sberbank.ru:9443/api/v2/oauth` and chat completions at `https://api.giga.chat`. If the local trust store does not include the required CA, set `GIGACHAT_VERIFY_SSL=false` only for a local demo.

YandexGPT uses the Foundation Models completion API. The service-account key needs access to the folder in `YANDEX_FOLDER_ID`.

## Quick start

Python 3.11 or 3.12.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Index the sample knowledge base (the first run downloads the local embedding model):

```bash
support-assistant ingest
```

### Local model with Ollama

1. Install [Ollama](https://ollama.com) and pull a chat model, for example `ollama pull llama3.1`.
2. In `.env` keep `LLM_PROVIDER=openai` and point `OPENAI_BASE_URL` at `http://localhost:11434/v1`.
3. Start the API and, if you have a bot token, the Telegram bot:

```bash
support-assistant api
support-assistant bot
```

### GigaChat or YandexGPT keys

GigaChat:

```env
LLM_PROVIDER=gigachat
GIGACHAT_CREDENTIALS=your_base64_authorization_key
GIGACHAT_SCOPE=GIGACHAT_API_PERS
GIGACHAT_MODEL=GigaChat
```

YandexGPT:

```env
LLM_PROVIDER=yandexgpt
YANDEX_API_KEY=your_api_key
YANDEX_FOLDER_ID=your_folder_id
YANDEX_MODEL=yandexgpt-lite
```

### Docker

```bash
cp .env.example .env
# For Docker, point OPENAI_BASE_URL at the host, e.g. http://host.docker.internal:11434/v1
docker compose up --build
```

The API listens on [http://localhost:8000](http://localhost:8000). Health: `GET /health`.

## Add your own documents

1. Put `.md`, `.txt`, `.pdf` and `.docx` files into `examples/kb` or another folder.
2. Set `KB_DIR` to that folder.
3. Run `support-assistant ingest` or the admin command `/reindex`.

PDF pages become citation page numbers. DOCX files are split into logical pages by length, or by a paragraph that contains `---PAGE---`.

## Telegram and API usage

Telegram:

- `/start` — greeting and scope.
- Any free-text question — grounded answer, citations, **Helpful** / **Not helpful**, **Call a manager**.
- **Call a manager** — creates a ticket and notifies `TELEGRAM_ADMIN_IDS`.
- Admin only: `/reindex`, `/stats`, `/export` (CSV of tickets and feedback).

HTTP widget:

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "How long does city delivery take?", "session_id": "web-42"}'
```

Response fields: `answer`, `language`, `refused`, `offer_handoff`, `sources`, `ticket_id`, `session_id`, `confidence`.

## Project structure

```
.
├── src/support_assistant/   # application package
├── examples/kb/             # synthetic Russian and English knowledge base
├── tests/                   # pytest, fake LLM and embeddings
├── .env.example
├── Dockerfile
├── docker-compose.yml
└── .github/workflows/ci.yml
```

## Adapt for a client

1. Replace the Cedar Lane Goods documents with the client's policies, keeping one topic per file.
2. Choose the LLM the client already uses: Ollama on a local server, GigaChat or YandexGPT in Russia, or another OpenAI-compatible gateway.
3. Set Telegram admin chat ids and the bot token.
4. Tune `CHUNK_SIZE`, `RETRIEVAL_TOP_K` and `CONFIDENCE_THRESHOLD` on real questions.
5. Point the website widget at `POST /ask` and keep the same `session_id` for a conversation.
6. Export tickets and feedback with `/export` and review “not helpful” cases to improve the documents.

This remains a demo: add authentication, rate limits, audit logs and a production vector store before putting it in front of real customers.

## Tests

```bash
ruff check src tests
pytest -q
```

CI runs ruff and pytest on Python 3.11 and 3.12.

---

# Ассистент поддержки Cedar Lane

**Демо-проект.** Это пример для портфолио, а не готовая промышленная служба поддержки. Репозиторий показывает, как собрать RAG-ассистента: он отвечает на вопросы клиентов по документам компании и передаёт диалог человеку, если в документах нет ответа.

**Автор:** Anton Rogachev, Python-разработчик, открыт для фриланса. Почта: [antoxa.rogachev@gmail.com](mailto:antoxa.rogachev@gmail.com), Telegram: [https://t.me/The_RealGrinch](https://t.me/The_RealGrinch).

Учебная база знаний принадлежит вымышленному магазину **Cedar Lane Goods** («Кедровая Лавка»). Названия, адреса, цены и правила придуманы.

## Польза для бизнеса

- **Ответы 24/7.** Клиент узнаёт условия доставки, возврата, оплаты и гарантии вечером и в выходные, не дожидаясь менеджера.
- **Меньше часов менеджеров.** Типовые вопросы закрывает ассистент. Люди занимаются исключениями, претензиями и продажами.
- **Передача человеку.** Если уверенность поиска низкая или клиент просит сотрудника, ассистент вежливо отказывается, создаёт заявку и уведомляет админ-чаты в Telegram.

## Возможности

- Загрузка Markdown, TXT, PDF (`pypdf`) и DOCX (`python-docx`) из папки с документами.
- Нарезка на фрагменты с перекрытием; у каждого фрагмента есть `source` и `page`.
- Локальные мультиязычные эмбеддинги по умолчанию (FastEmbed).
- Сменное векторное хранилище: ChromaDB, FAISS или память.
- Провайдеры LLM через конфиг: OpenAI-совместимый endpoint (OpenAI, Ollama, LM Studio, vLLM), GigaChat, YandexGPT.
- Ответ на языке пользователя со ссылками на источники.
- Порог уверенности: если ответа нет в документах, ассистент отказывается и предлагает менеджера.
- Короткий цикл инструментов: `search_knowledge_base`, `create_ticket`.
- Telegram-бот на aiogram 3 и HTTP-метод `POST /ask` для виджета на сайте.
- SQLite для диалогов, заявок и оценок.
- Docker, docker-compose, pytest без сети и без скачивания моделей.

## Архитектура

Схема совпадает с диаграммой в английской части: каналы Telegram и FastAPI вызывают агента; агент ищет фрагменты в векторном индексе, при необходимости вызывает инструменты и обращается к выбранному LLM; диалоги, заявки и оценки пишутся в SQLite.

## Поддерживаемые LLM

| `LLM_PROVIDER` | Когда использовать | Что задать |
| --- | --- | --- |
| `openai` | OpenAI, Ollama, LM Studio, vLLM | `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL` |
| `gigachat` | GigaChat, частый выбор клиентов в России | `GIGACHAT_CREDENTIALS`, `GIGACHAT_SCOPE`, `GIGACHAT_MODEL` |
| `yandexgpt` | YandexGPT | `YANDEX_API_KEY`, `YANDEX_FOLDER_ID`, `YANDEX_MODEL` |

## Быстрый старт

Нужен Python 3.11 или 3.12.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
support-assistant ingest
```

Локально через Ollama: установите Ollama, скачайте модель (`ollama pull llama3.1`), оставьте `LLM_PROVIDER=openai` и `OPENAI_BASE_URL=http://localhost:11434/v1`, затем запустите `support-assistant api` и `support-assistant bot`.

Для GigaChat укажите `LLM_PROVIDER=gigachat` и ключ авторизации. Для YandexGPT — `LLM_PROVIDER=yandexgpt`, API-ключ и идентификатор каталога.

Docker:

```bash
cp .env.example .env
docker compose up --build
```

## Свои документы

Положите файлы `.md`, `.txt`, `.pdf`, `.docx` в папку базы знаний, задайте `KB_DIR` и выполните `support-assistant ingest` или команду `/reindex`.

## Telegram и API

- `/start` — приветствие.
- Свободный текст — ответ по документам, кнопки «Полезно», «Не полезно», «Позвать менеджера».
- «Позвать менеджера» создаёт заявку и пишет администраторам из `TELEGRAM_ADMIN_IDS`.
- Команды администратора: `/reindex`, `/stats`, `/export`.

Виджет сайта отправляет `POST /ask` с полями `question`, `session_id` и необязательным `language`.

## Структура проекта

Исходный код лежит в `src/support_assistant`, примеры документов — в `examples/kb`, тесты — в `tests`. Конфиг описан в `.env.example`. Секреты в репозиторий не входят.

## Как адаптировать под клиента

1. Заменить учебные документы политиками клиента.
2. Выбрать LLM: локальная Ollama, GigaChat или YandexGPT.
3. Прописать токен бота и id админ-чатов.
4. Подобрать размер чанка, `top-k` и порог уверенности на реальных вопросах.
5. Подключить виджет сайта к `POST /ask`.
6. Разбирать выгрузку `/export`, особенно оценки «не полезно».

Перед работой с настоящими клиентами нужны авторизация, лимиты запросов, журнал аудита и промышленное хранилище.

## Тесты

```bash
ruff check src tests
pytest -q
```
