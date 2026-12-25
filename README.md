# Finance Buddy Chatbot

A small personal-finance API: log expenses, get a monthly summary, and talk to an assistant that understands "coffee 40 pounds" and files it for you. Built with FastAPI, SQLModel and Gemini through its OpenAI-compatible endpoint.

**Stack:** Python · FastAPI · SQLModel (SQLite/Postgres) · OpenAI Python SDK → Gemini

---

## The problem

Budget apps fail for a boring reason: logging an expense takes too many taps, so people stop. The useful version is a chat box where a sentence like `spent 120 on groceries` is both the entry and the conversation. This project is that backend: a CRUD layer for expenses, a monthly summary, and one chat endpoint that parses the message, stores what it finds and replies with the month's context in view.

## How it works

```
POST /chat  {user_id, message}
        │
        ├─► LLM extraction pass  →  {amount, category, note}   (JSON mode)
        │        └─ if amount found: INSERT into expenses
        │
        ├─► load this month's expenses for the user
        │
        └─► LLM chat pass (system prompt + month context + user message)
                 └─► reply
```

Two separate model calls: extraction runs at `temperature=0` with a JSON response format, chat runs warmer with the user's own spending as context. Keeping them apart means the logging path stays deterministic while the conversation stays natural.

## Endpoints

| Method | Path | What it does |
|---|---|---|
| `GET` | `/health` | Liveness plus the configured model name |
| `POST` | `/expenses` | Log an expense manually |
| `GET` | `/expenses?user_id=...&days=30` | List recent expenses |
| `GET` | `/summary?user_id=...` | Month total and per-category totals |
| `POST` | `/expenses/extract?message=...` | Parse free text into an expense **without** saving it |
| `POST` | `/chat` | Chat with the assistant, auto-logging expenses it finds |

## Setup

```bash
git clone https://github.com/mahmoudsrag/finance-buddy-chatbot.git
cd finance-buddy-chatbot

python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env        # then put your Gemini key in GEMINI_API_KEY
uvicorn app.main:app --reload
```

Interactive docs: http://127.0.0.1:8000/docs

### Environment variables

| Variable | Default | Notes |
|---|---|---|
| `GEMINI_API_KEY` | — | Required for `/chat` and `/expenses/extract`; get one at aistudio.google.com |
| `GEMINI_BASE_URL` | `https://generativelanguage.googleapis.com/v1beta/openai/` | Any OpenAI-compatible endpoint works |
| `MODEL_NAME` | `gemini-2.5-flash` | Change to any model the endpoint serves |
| `DATABASE_URL` | `sqlite:///./finance_buddy.db` | Swap for `postgresql+psycopg://...` in production |
| `CURRENCY` | `EGP` | Used in prompts and the summary |

## Example

```bash
curl -X POST localhost:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"user_id":"demo","message":"spent 120 on groceries today"}'
```

```json
{
  "reply": "Logged 120 EGP for groceries. You are at 120 EGP so far this month, all of it on food.",
  "expenses_logged": 1
}
```

## Project structure

```
.
├── app/
│   ├── main.py      # FastAPI routes
│   ├── models.py    # SQLModel tables and request/response schemas
│   ├── db.py        # engine, session dependency, table creation
│   ├── llm.py       # Gemini client, prompts, extraction
│   └── config.py    # environment settings
├── requirements.txt
└── .env.example
```

## Design notes

- **No keys in the repo.** Everything secret comes from the environment, and `.env` is git-ignored.
- **SQLite by default, Postgres by URL.** SQLModel means the same models work on both; only `DATABASE_URL` changes.
- **The model never invents spending.** The summary and context are computed in SQL and passed in as text; the prompt explicitly forbids inventing numbers.
- **Extraction is separate from conversation** so a bad parse cannot corrupt the reply, and `/expenses/extract` lets you test the parser alone.
- **Limitations:** single-user-per-call (no auth yet), no budgets table, no currency conversion, and `date.today()` uses server time. The next steps are auth, a `budgets` table with alerts, and tests around the extraction prompt.

## License

MIT — see [LICENSE](LICENSE).
