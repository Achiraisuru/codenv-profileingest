# Portfolio RAG Backend Template

A FastAPI backend template for building a chatbot that answers questions about
you, based on your own portfolio. It reads your Markdown or plain text files,
splits them into sections, turns each section into a vector with Gemini, and
stores the vectors in Postgres.

Each deployment is for one person: everything in your storage is treated as one
portfolio.

Your portfolio files stay in your own private storage. This repository contains
only code and a made-up sample portfolio.

## Status

This template is still being built.

| Part | Status |
| --- | --- |
| Load files from `data/` or Vercel Blob | Ready |
| Clean and split text into chunks | Ready |
| Create embeddings with Gemini | Ready |
| Database tables and health checks | Ready |
| Ingestion pipeline | Ready |
| GitHub Actions (ingestion and CI) | Not ready yet |
| Question answering API | Ready |
| Login and rate limits | Not ready yet |

## What you need

- [uv](https://docs.astral.sh/uv/getting-started/installation/), which also
  installs the right Python version (3.14)
- A [Gemini API key](https://aistudio.google.com/apikey)
- A Postgres database with [pgvector](https://github.com/pgvector/pgvector),
  such as a free [Neon](https://neon.com) project
- Optional: a private [Vercel Blob](https://vercel.com/docs/vercel-blob) store
  for your real portfolio files

> **Privacy:** on Gemini's free tier, Google may use the text you send to
> improve its products. Turn on billing for your Gemini project before you use
> your real portfolio.

## Setup

### 1. Get the code

Create your own copy of this repository, clone it, and open the folder in a
terminal. Then install the packages:

```bash
uv sync
```

### 2. Add your settings

```bash
cp .env.example .env
```

Open `.env` and fill in your values:

| Variable | Required | Description |
| --- | --- | --- |
| `GEMINI_API_KEY` | Yes | Your Gemini API key |
| `CHAT_MODEL` | Yes | Gemini model that writes the answers, such as `gemini-3.5-flash-lite` |
| `EMBEDDING_MODEL` | Yes | Keep `gemini-embedding-001` |
| `EMBEDDING_DIMENSIONS` | Yes | Vector size. Keep `1536` |
| `DATABASE_URL` | Yes | Postgres address, starting with `postgresql://` |
| `SOURCE_TYPE` | No | `local` reads `data/` (default), `blob` reads Vercel Blob |
| `BLOB_READ_WRITE_TOKEN` | For `blob` | Read-write token of your Blob store |
| `LOG_LEVEL` | No | `DEBUG`, `INFO` (default), `WARNING` or `ERROR` |

Never commit `.env`. It contains your passwords and keys.

### 3. Create the database tables

```bash
uv run alembic upgrade head
```

This turns on pgvector and creates the `documents` and `chunks` tables. The
schema is managed with [Alembic](https://alembic.sqlalchemy.org) migrations, so
run the same command after pulling an update. It applies only what is new.

### 4. Start the API

```bash
uv run fastapi dev
```

Check that everything works:

| Address | Expected result |
| --- | --- |
| <http://127.0.0.1:8000/health/live> | `{"status": "ok"}`: the app is running |
| <http://127.0.0.1:8000/health/ready> | `{"status": "ok"}`: the database works too |
| <http://127.0.0.1:8000/docs> | Interactive API docs |

## Writing portfolio files

Use `.md` or `.txt` files. In Markdown files, headings decide how the text is
split, so use them like this:

```markdown
# Jane Doe

## Skills

Python, FastAPI, PostgreSQL

## Projects

### Payment system

Built with FastAPI and PostgreSQL.
```

- Use `#` for the name, `##` for sections, and `###` for each job or project.
- Leave a space after the `#` marks.
- Use one file or several, such as `about.md` and `projects.md`. Folders are
  optional and only help you stay organised.
- Only add files about yourself. The chatbot treats all of them as yours.

### Where to put the files

- **Testing on your computer:** put them in `data/` and set `SOURCE_TYPE=local`.
  Do not commit your real portfolio to a public repository.
- **Your real portfolio:** upload the files to a **private** Vercel Blob store, set
  `SOURCE_TYPE=blob` and add `BLOB_READ_WRITE_TOKEN`.

To see which files are found:

```bash
uv run python -c "from src.ingestion.loader import load_documents; print(load_documents().model_dump_json(indent=2))"
```

## Saving your files to the database

Run this after you add, change or delete files:

```bash
uv run python -m src.ingestion.pipeline
```

It makes the database match your files:

- New and changed files are embedded and saved.
- Unchanged files are skipped, so you do not pay for them again.
- Deleted files are removed from the database.
- If a file cannot be read, its earlier version is kept and the command fails.

The database matches the source in `SOURCE_TYPE`. If you switch between `local`
and `blob`, the next run replaces the files from the other source.

## Asking questions

Save your files to the database first, then start the API and send a question:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What databases does John know?"}'
```

```json
{
  "answer": "John Doe knows PostgreSQL, MySQL, and MongoDB.",
  "sources": [
    {
      "source": "content.md",
      "section": "John Doe – Software Engineer > Technical Skills"
    }
  ]
}
```

Answers use only your portfolio. If it does not contain the answer, the API says
so and `sources` is empty. Questions can have up to 500 characters.

> **Do not put the API on the public internet yet.** It has no login or rate
> limits, so anyone could use up your Gemini credits.

## Changing the embedding model

Vectors from different models cannot be compared. If you change
`EMBEDDING_MODEL` or `EMBEDDING_DIMENSIONS`, every file must be embedded again.
The next ingestion run does this for a new model name.
A different vector size also needs a migration that changes the
`chunks.embedding` column.

## Development

### Checking your code

```bash
uv run ruff check --fix .
uv run ruff format .
uv run mypy
```

[Ruff](https://docs.astral.sh/ruff/) checks and formats the code, and
[mypy](https://mypy.readthedocs.io) checks the types.

### Changing the database schema

Edit `src/db/models.py`, then create a migration, review it and apply it:

```bash
uv run alembic revision --autogenerate -m "Describe the change"
uv run alembic upgrade head
```

To undo the latest migration, run `uv run alembic downgrade -1`.

### Running the tests

```bash
uv run pytest
```

The tests need no setup. They use made-up settings and never connect to your
database or call Gemini.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `Field required` at startup | A required variable is missing from `.env` |
| `/health/ready` returns 503 | Check `DATABASE_URL`. The full error is in the terminal |
| `BLOB_READ_WRITE_TOKEN is not set` | Add the token, or set `SOURCE_TYPE=local` |
| Gemini returns `429` | You reached a usage limit. Wait and try again |
| Gemini returns `402` | Your prepaid Gemini credits have run out |

## Project structure

```text
.github/workflows/  ingestion workflow
src/
├── api/routes/   API endpoints
├── core/         settings and logging
├── db/           database connection, tables and queries
├── ingestion/    load, clean, split and save files
├── providers/    Gemini embeddings and answers
├── rag/          find chunks and answer questions
└── schemas/      data models
data/             sample portfolio for local testing
migrations/       database schema changes (Alembic)
tests/            automated tests
```
