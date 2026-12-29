<div align="center">

# Portfolio RAG API

**A production-ready FastAPI template for adding a grounded, citation-backed AI chatbot to your portfolio site.**

[![CI](https://github.com/Achiraisuru/codenv-profileingest/actions/workflows/ci.yml/badge.svg)](https://github.com/Achiraisuru/codenv-profileingest/actions/workflows/ci.yml)
[![Coverage](https://github.com/Achiraisuru/codenv-profileingest/raw/badges/coverage.svg)](https://github.com/Achiraisuru/codenv-profileingest/actions/workflows/ci.yml)
[![Python 3.14](https://img.shields.io/badge/python-3.14-blue)](.python-version)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

</div>

Portfolio RAG API indexes Markdown and text files in Postgres with pgvector, and
uses Gemini to answer visitors' questions with citations. Each deployment serves
one person's portfolio, and you can [deploy your own](#deployment) in under 30
minutes.

## Table of contents

- [Features](#features)
- [Architecture](#architecture)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [Usage](#usage)
  - [Adding content](#adding-content)
  - [Running ingestion](#running-ingestion)
  - [Asking questions](#asking-questions)
- [API reference](#api-reference)
- [Deployment](#deployment)
  - [Ingestion with GitHub Actions](#ingestion-with-github-actions)
- [Tracing](#tracing)
- [Security](#security)
- [Development](#development)
  - [Project structure](#project-structure)
  - [Changing the embedding model](#changing-the-embedding-model)
- [Contributing](#contributing)
- [License](#license)

## Features

- **Grounded answers:** responses are based on the portfolio and cite the
  sections used.
- **Streaming:** answers are available as JSON or Server-Sent Events.
- **Incremental ingestion:** only new and changed files are embedded, and deleted
  files are removed.
- **Private content:** files are read from a private Vercel Blob store, or from a
  local folder during development.
- **Cost control:** per-visitor and daily question limits, stored in Postgres.
- **Tracing:** optional [Langfuse](https://langfuse.com) traces with the search
  results, token usage, cost and latency of each question.
- **Tooling:** Alembic migrations, Ruff, strict mypy, pytest and GitHub Actions.

## Architecture

![Architecture: ingestion saves embedded chunks to Postgres, and the query API searches them to generate answers, with optional tracing in Langfuse](docs/architecture.drawio.svg)

Ingestion runs on demand, from the command line or GitHub Actions. The API
handles questions only and never modifies the indexed content.

## Quick start

### Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- A [Gemini API key](https://aistudio.google.com/apikey)
- A Postgres database with [pgvector](https://github.com/pgvector/pgvector), such
  as [Neon](https://neon.com) or [Supabase](https://supabase.com)

### Installation

Create a repository from this template, clone it, then run:

```bash
uv sync
cp .env.example .env
```

Set `GEMINI_API_KEY` and `DATABASE_URL` in `.env`. Then create the tables, index
the sample portfolio and start the API:

```bash
uv run alembic upgrade head
uv run python -m src.ingestion.pipeline
uv run fastapi dev
```

Send a question:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What databases does John know?"}'
```

Interactive API documentation is available at <http://127.0.0.1:8000/docs>.

## Configuration

Settings are read from environment variables, or from `.env` during development.

| Variable | Default | Description |
| --- | --- | --- |
| `GEMINI_API_KEY` | Required | Gemini API key |
| `DATABASE_URL` | Required | Postgres connection string |
| `EMBEDDING_MODEL` | Required | Embedding model, `gemini-embedding-001` |
| `EMBEDDING_DIMENSIONS` | Required | Vector size, `1536` |
| `CHAT_MODEL` | Required by the API | Model that generates answers, such as `gemini-3.5-flash-lite` |
| `SOURCE_TYPE` | `local` | Content source: `local` (`data/`) or `blob` (Vercel Blob) |
| `BLOB_READ_WRITE_TOKEN` | Required for `blob` | Vercel Blob read-write token |
| `ALLOWED_ORIGINS` | `[]` | JSON list of origins allowed by CORS, such as `["https://example.com"]` |
| `QUESTIONS_PER_MINUTE` | `10` | Question limit per visitor |
| `QUESTIONS_PER_DAY` | `500` | Question limit across all visitors |
| `LANGFUSE_PUBLIC_KEY` | None | Langfuse public key. Tracing is off without both keys |
| `LANGFUSE_SECRET_KEY` | None | Langfuse secret key |
| `LANGFUSE_BASE_URL` | `https://cloud.langfuse.com` | Langfuse region or self-hosted URL |
| `LANGFUSE_TRACING_ENVIRONMENT` | `development` | Environment shown in Langfuse, such as `production` |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING` or `ERROR` |

> [!IMPORTANT]
> On Gemini's free tier, Google may use submitted content to improve its
> products. Enable billing before indexing personal data.

> [!NOTE]
> On Supabase, set `DATABASE_URL` to the **Transaction pooler** connection string,
> because the direct connection requires IPv6 by default.

## Usage

### Adding content

Portfolio files can be `.md` or `.txt`, in any folder structure. Markdown is split
at `#`, `##` and `###` headings, so give each role or project its own heading:

```markdown
# Jane Doe

## Projects

### Payment system

Built with FastAPI and PostgreSQL.
```

Everything that is indexed can appear in an answer. Include only information that
is suitable for the public.

### Running ingestion

```bash
uv run python -m src.ingestion.pipeline
```

Each run synchronises the database with the source selected by `SOURCE_TYPE`:

| File | Result |
| --- | --- |
| New or changed | Embedded and saved |
| Unchanged | Skipped |
| Deleted from the source | Removed from the database |
| Unreadable or empty | Previous version kept, and the run exits with an error |

If the source contains no supported files, the run fails without changing the
database.

> [!WARNING]
> Use separate databases for `local` and `blob`. Running the pipeline against the
> other source replaces the indexed content.

### Asking questions

`POST /api/v1/query` returns the complete answer, as in the
[quick start](#quick-start). To receive the answer as it is written, use the
streaming endpoint:

```bash
curl -N -X POST http://127.0.0.1:8000/api/v1/query/stream \
  -H "Content-Type: application/json" \
  -d '{"question": "What projects has John built?"}'
```

The [API reference](#api-reference) describes the responses and errors.

## API reference

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/api/v1/query` | Returns the complete answer |
| `POST` | `/api/v1/query/stream` | Streams the answer |
| `GET` | `/health/live` | Reports that the process is running |
| `GET` | `/health/ready` | Reports that the database is reachable |

Both query endpoints accept a question of up to 500 characters:

```json
{ "question": "What databases does John know?" }
```

### Response

```json
{
  "answer": "John knows PostgreSQL, MySQL and MongoDB.",
  "sources": [
    {
      "source": "content.md",
      "section": "John Doe – Software Engineer > Technical Skills"
    }
  ]
}
```

`sources` is empty when the portfolio does not contain the answer.

### Streaming

| Event | Data |
| --- | --- |
| `text` | Next part of the answer, as a JSON string |
| `sources` | List of sources. Always the last event of a complete answer |
| `error` | Error message. The answer is incomplete |

<details>
<summary>TypeScript client</summary>

```ts
async function askStream(question: string, onText: (text: string) => void) {
  const response = await fetch(`${API_URL}/api/v1/query/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  if (!response.ok || !response.body) throw new Error(`Status ${response.status}`);

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) throw new Error("The answer was cut off");

    buffer += value;
    const events = buffer.split("\n\n");
    buffer = events.pop() ?? ""; // the last event may be incomplete

    for (const event of events) {
      const [, name, data] = event.match(/^event: (.*)\ndata: (.*)$/) ?? [];
      if (name === "text") onText(JSON.parse(data));
      if (name === "error") throw new Error(JSON.parse(data));
      if (name === "sources") return JSON.parse(data);
    }
  }
}
```

</details>

### Errors

| Status | Cause |
| --- | --- |
| `422` | The question is empty or too long |
| `429` | A question limit was reached. `Retry-After` contains the wait in seconds |
| `503` | Gemini or the database is unavailable |

## Deployment

The template is designed for [Vercel](https://vercel.com/docs/frameworks/backend/fastapi):

1. Import the repository and set the [environment variables](#configuration),
   with `ALLOWED_ORIGINS` set to the production site.
2. Apply the migrations to the production database with
   `uv run alembic upgrade head`.
3. Upload the portfolio files to Vercel Blob, then
   [run the ingestion](#ingestion-with-github-actions).
4. Deploy, then confirm that `/health/ready` returns `200`.

### Ingestion with GitHub Actions

The **Ingest portfolio** workflow indexes the files in Vercel Blob. Configure it
under **Settings > Secrets and variables > Actions**:

| Type | Names |
| --- | --- |
| Secrets | `GEMINI_API_KEY`, `DATABASE_URL`, `BLOB_READ_WRITE_TOKEN` |
| Variables | `EMBEDDING_MODEL`, `EMBEDDING_DIMENSIONS` |

After updating the Blob store, start it from **Actions > Ingest portfolio > Run
workflow**.

## Tracing

To record questions in Langfuse, create a project and set `LANGFUSE_PUBLIC_KEY`
and `LANGFUSE_SECRET_KEY`. Each question becomes one trace, with the sections found,
the Gemini call and any error. Ingestion is not traced.

Traces are sent before the request ends, because Vercel can pause the process
afterwards. If Langfuse is unreachable, answers still work, but requests take up to
three seconds longer.

## Security

- The query endpoints are public by design. CORS restricts browsers only, so the
  question limits are what cap usage.
- Visitors are identified by the `x-forwarded-for` header, which Vercel
  overwrites. On other platforms, make sure that clients cannot set it.
- Visitor IP addresses are stored for rate limiting, and deleted when the first
  question of the next day (UTC) arrives.
- The migrations enable row-level security without policies, so public APIs such as
  Supabase's Data API cannot read the tables. Use the same database role for the
  migrations and the app.
- With tracing on, questions, answers and portfolio sections are sent to Langfuse.
  IP addresses are not. Mention this in the site's privacy notice.

## Development

| Task | Command |
| --- | --- |
| Run the tests | `uv run pytest` |
| Measure test coverage (CI requires 80%) | `uv run pytest --cov=src --cov-report=term-missing` |
| Lint | `uv run ruff check --fix .` |
| Format | `uv run ruff format .` |
| Check types | `uv run mypy` |
| Create a migration | `uv run alembic revision --autogenerate -m "Description"` |
| Apply migrations | `uv run alembic upgrade head` |
| Revert the last migration | `uv run alembic downgrade -1` |

The tests use fakes for Gemini and the database, so they need no credentials. CI
runs the tests, linting, formatting and type checks on pull requests and on pushes
to `main`.

### Project structure

```text
src/
├── api/          Routes and question limits
├── core/         Configuration and logging
├── db/           Models, sessions and queries
├── ingestion/    Loading, cleaning, chunking and synchronisation
├── providers/    Gemini and Langfuse clients
├── rag/          Retrieval and answer generation
└── schemas/      Request, response and domain models
migrations/       Alembic migrations
tests/            Test suite
data/             Sample portfolio
docs/             Architecture diagram, editable in draw.io
```

### Changing the embedding model

Vectors from different models are not comparable. After changing
`EMBEDDING_MODEL`, update it in every environment and run the ingestion again,
which re-embeds all files. Changing `EMBEDDING_DIMENSIONS` also requires a
migration that clears `documents` and changes the type of `chunks.embedding`.

## Contributing

Contributions are welcome. Read the [contributing guide](CONTRIBUTING.md) before
opening a pull request, and report vulnerabilities through the
[security policy](SECURITY.md).

## License

Released under the [MIT License](LICENSE).
