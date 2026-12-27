# agent-ctl

An orchestration platform for coding-agent task runs: dispatch tasks to
multiple agent providers, enforce per-run tool/MCP permissions, watch
execution live, get every run automatically evaluated, and compare
outcomes side by side — with an optional RAG knowledge base for
grounding tasks in project-specific context.

Built as a demonstration of the full stack behind agent-driven
development infrastructure: agent loops, tool/data integrations,
permissions, RAG, and evals — not just any one of them in isolation.

---

## What it does

```mermaid
flowchart TD
UI["React UI"] -->|POST /v1/runs| API["FastAPI: check policy, key, concurrency"]
API -->|202, queued| BG["Background run with permission snapshot"]
KB[("Postgres + pgvector")] -->|optional RAG context| BG
BG --> P{"Provider"}
P --> S["Simulated agent"]
P --> A["Anthropic agent"]
S --> ST["Run steps saved to Postgres"]
A --> ST
ST -->|SSE stream| UI
ST --> E["Evaluators: rule-based + LLM judge"]
E --> R["Eval results, compare runs"]
```

1. **Dispatch a task** to a coding agent under a named, reusable
   permission policy (which tools and MCP servers it's allowed to use).
2. **Watch it run live** — every thought, tool call, and result streams
   to the UI in real time via Server-Sent Events as the agent executes.
3. **Every completed run is automatically evaluated** by two independent
   evaluators: fast deterministic checks (did it produce output? did
   any tool fail?) and an LLM-as-a-Judge that scores task completion,
   clarity, and reliability.
4. **Compare multiple runs** side by side to see which approach, model,
   or configuration produced the better outcome.
5. **Ground tasks in a knowledge base** — ingest documents, and agents
   can retrieve relevant context via pgvector similarity search before
   they start working.

## Runs with zero API keys

The default agent provider and evaluator are **simulated**: no network
calls, no cost, fully deterministic-enough to demo and test against.
Every feature — dispatch, live streaming, permission enforcement,
evaluation, comparison — works end to end without any credentials.

Set `AGENTCTL_ANTHROPIC_API_KEY` to unlock the **real** provider: an
actual tool-calling agent loop against Claude, with the exact same
permission enforcement applied to the model's real tool-call requests
(see [`docs/architecture.md`](docs/architecture.md) for how that's
proven, not just claimed).

---

## Stack

| Layer | Choice |
| :--- | :--- |
| Backend | FastAPI (Python), fully async |
| Frontend | React + TypeScript, Vite |
| Database | **PostgreSQL + pgvector** — one database, not a polyglot setup ([why](docs/architecture.md)) |
| Agent providers | Simulated (default) + real Claude API |
| Evaluation | Rule-based + LLM-as-a-Judge (simulated + real Claude modes) |

---

## Quick start

### Docker (recommended)

```bash
cp .env.example .env
# optionally set AGENTCTL_ANTHROPIC_API_KEY in .env to enable the real provider
docker compose up --build
```

- Frontend: [http://localhost:5173](http://localhost:5173)
- API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### Local development

**Backend:**
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# requires a running Postgres with pgvector — see db/init.sql
uvicorn main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

---

## Running tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest -v
```

**27 tests, zero external dependencies** — no Postgres, no API keys,
no network access required. Every provider, evaluator, and service is
tested against fakes or in isolation. See individual test files for
what each covers.

---

## Project structure

```text
agentctl/
├── backend/
│   ├── main.py                      # FastAPI app factory
│   ├── app/
│   │   ├── models/                    # SQLAlchemy ORM (6 tables, Postgres + pgvector)
│   │   ├── schemas/                    # Pydantic request/response contracts
│   │   ├── agents/                     # SimulatedAgentProvider + AnthropicAgentProvider
│   │   ├── evals/                      # RuleBasedEvaluator + LLMJudgeEvaluator
│   │   ├── rag/                        # Chunking, embeddings, pgvector retrieval
│   │   ├── services/                   # Orchestration, permissions, concurrency, comparison
│   │   ├── routers/                    # 5 routers, 12 endpoints (incl. SSE log streaming)
│   │   └── core/                       # Config, logging, exceptions, DB session, auth
│   └── tests/                        # 27 tests, fully isolated
├── frontend/
│   └── src/
│       ├── pages/                      # Runs, New Run, Run Detail (live logs), Compare, Permissions, Knowledge Base
│       ├── api/                        # Typed client + SSE stream helper
│       └── components/                 # Shared UI (status/verdict badges)
├── db/
│   └── init.sql                     # Enables the pgvector extension
├── docs/
│   └── architecture.md              # Design decisions and their reasoning
└── docker-compose.yml
```

---

## How this maps to the role

This project was built specifically to exercise the areas emphasized
in a full-stack engineering role centered on agent-driven development:

- **Agent loops, tool/data integrations, permissions, and security** —
  the core of the platform: every agent run executes under an
  enforced, snapshotted permission grant (see
  [`docs/architecture.md`](docs/architecture.md#permission-enforcement-snapshotting-not-just-checking)),
  proven against both the simulated provider and a real Claude
  tool-calling loop.
- **Context management, RAG, and evals for testing agent workflows** —
  a working pgvector-backed knowledge base, and every run is scored by
  two independent evaluation methods automatically.
- **Backend APIs, data pipelines, React frontends** — FastAPI + async
  SQLAlchemy + React/TypeScript, with a deliberate single-database data
  model rather than default-reaching for a polyglot setup.
- **Coding agents as a default workflow** — this project was built
  using Claude as the primary development tool, iteratively, the same
  way the role describes as its expected working style.
- **Production concerns: observability, reliability** — structured
  logging, graceful failure handling in the run orchestrator (a
  provider exception marks the run `FAILED` with the error captured,
  never leaves it stuck), an explicit concurrency ceiling, and a live
  log stream for real-time visibility into what an agent is doing.

See [`docs/architecture.md`](docs/architecture.md) for the full
reasoning behind the significant decisions, including what was
deliberately left out of scope and why.
