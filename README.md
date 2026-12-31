# ИИ-ассистент поддержки по документам компании

**Русский** · [English](README.en.md)

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![CI](https://github.com/TonyGrey13/ai-support-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/TonyGrey13/ai-support-assistant/actions/workflows/ci.yml)

Демонстрационный проект на тестовых данных. Адаптирую под ваши задачи.

Ассистент отвечает клиентам по загруженным документам компании в Telegram и через HTTP API для виджета на сайте. Если в документах нет ответа, он предлагает передать вопрос менеджеру.

```mermaid
flowchart LR
    KB[(документы)] --> ING[загрузка] --> VS[(индекс)]
    TG[Telegram] --> AG[агент]
    API[POST /ask] --> AG
    AG --> VS
    AG --> LLM[LLM]
    AG --> DB[(SQLite)]
```

## Для кого

Для магазинов и сервисных компаний, которым нужно отвечать на типовые вопросы о доставке, оплате, возврате и гарантии без ожидания менеджера. Клиент получает ответ со ссылкой на источник; сложный случай уходит человеку заявкой.

Тестовая база знаний принадлежит вымышленному магазину **Cedar Lane Goods** («Кедровая Лавка»). Названия, адреса, цены и правила в `examples/kb` придуманы.

## Возможности

- Загрузка Markdown, TXT, PDF (`pypdf`) и DOCX (`python-docx`); нарезка с перекрытием, у фрагмента есть `source` и `page`.
- Локальные мультиязычные эмбеддинги FastEmbed; хранилище ChromaDB, FAISS (доп. зависимость) или память.
- LLM по конфигу: OpenAI-совместимый endpoint (OpenAI, Ollama, LM Studio, vLLM), GigaChat, YandexGPT.
- Ответ на языке вопроса (русский или английский) со ссылками на источники.
- Порог уверенности: если поиск не находит опору в документах, ассистент отказывается и предлагает менеджера.
- Инструменты `search_knowledge_base` и `create_ticket`.
- Telegram-бот на aiogram 3: `/start`, свободный текст, «Полезно» / «Не полезно», «Позвать менеджера»; админ `/reindex`, `/stats`, `/export`.
- FastAPI `POST /ask` и `GET /health`; SQLite для диалогов, заявок и оценок; Docker.
- Тесты с поддельными LLM и эмбеддингами: без сети и без скачивания моделей.

## Быстрый старт

Нужен Python 3.11 или новее. Для ответов нужен доступный LLM: в `.env.example` по умолчанию указан локальный Ollama.

```bash
git clone https://github.com/TonyGrey13/ai-support-assistant.git
cd ai-support-assistant
python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows
.venv\Scripts\activate
pip install -e .
cp .env.example .env
```

На Windows вместо `cp` используйте `copy .env.example .env`.

Индексация тестовой базы (первый запуск скачивает локальную модель эмбеддингов). Если индекс пуст, API и бот проиндексируют папку при старте:

```bash
support-assistant ingest
```

Ollama: установите [Ollama](https://ollama.com), выполните `ollama pull llama3.1`, оставьте `LLM_PROVIDER=openai` и `OPENAI_BASE_URL=http://localhost:11434/v1`. Затем:

```bash
support-assistant api
support-assistant bot
```

Для бота задайте `TELEGRAM_BOT_TOKEN`. API: [http://localhost:8000](http://localhost:8000), проверка `GET /health`.

### Docker

```bash
cp .env.example .env
# Из контейнера к Ollama на хосте: OPENAI_BASE_URL=http://host.docker.internal:11434/v1
docker compose up --build
```

Сервис `bot` нужен токен.

### Разработка и тесты

```bash
pip install -e ".[dev]"
ruff check src tests
pytest -q
```

CI гоняет ruff и pytest на Python 3.11 и 3.12.

## Пример использования

Telegram: `/start` — приветствие; свободный текст — ответ по документам и кнопки оценки и вызова менеджера; «Позвать менеджера» создаёт заявку и пишет в `TELEGRAM_ADMIN_IDS`; администратор вызывает `/reindex`, `/stats`, `/export`.

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Сколько идёт доставка по городу?", "session_id": "web-42"}'
```

В ответе: `answer`, `language`, `refused`, `offer_handoff`, `sources`, `ticket_id`, `session_id`, `confidence`. В запросе можно передать необязательное `language`.

## Настройка

Переменные перечислены в `.env.example`. Частые: `KB_DIR`, `LLM_PROVIDER`, `VECTOR_STORE`, `CHUNK_SIZE`, `CHUNK_OVERLAP`, `RETRIEVAL_TOP_K`, `CONFIDENCE_THRESHOLD`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ADMIN_IDS`.

| `LLM_PROVIDER` | Когда использовать | Что задать |
| --- | --- | --- |
| `openai` | OpenAI, Ollama, LM Studio, vLLM | `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL` |
| `gigachat` | GigaChat | `GIGACHAT_CREDENTIALS`, `GIGACHAT_SCOPE`, `GIGACHAT_MODEL` |
| `yandexgpt` | YandexGPT | `YANDEX_API_KEY`, `YANDEX_FOLDER_ID`, `YANDEX_MODEL` |

Ollama: `http://localhost:11434/v1`, ключ `ollama`, модель `llama3.1`. LM Studio: `http://localhost:1234/v1`. vLLM: `http://localhost:8000/v1`.

GigaChat использует OAuth `https://ngw.devices.sberbank.ru:9443/api/v2/oauth` и `https://api.giga.chat`. Если проверка сертификата не проходит, установите корневой сертификат НУЦ Минцифры в системное хранилище и оставьте проверку SSL включённой (`GIGACHAT_VERIFY_SSL=true`).

Для FAISS: `pip install -e ".[faiss]"` и `VECTOR_STORE=faiss`. Свои файлы `.md`, `.txt`, `.pdf`, `.docx` кладите в папку, задайте `KB_DIR` и выполните `support-assistant ingest` или `/reindex`. Страницы PDF становятся номерами в цитатах; DOCX делится по объёму текста или по абзацу `---PAGE---`.

## Контакты

**Антон Рогачев (Grinch)** · Заказать: [Telegram @The_RealGrinch](https://t.me/The_RealGrinch) · [Почта](mailto:antoxa.rogachev@gmail.com)
