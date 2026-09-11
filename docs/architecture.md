# Architecture

This document explains the significant design decisions behind agentctl,
and the reasoning behind them — not just what was built, but why.

## Why PostgreSQL + pgvector instead of a polyglot (Postgres + MongoDB) setup

The obvious "textbook" choice for a platform with both structured
records (runs, permissions, evals) and semi-structured/vector data
(the RAG knowledge base) is to reach for two databases — a relational
one for the structured side, a document store for the rest. This
project deliberately does **not** do that. Here's the reasoning:

1. **The "semi-structured" need is already covered.** PostgreSQL's
   `JSONB` columns (used on `AgentRun.metadata_json`,
   `KnowledgeDocument.metadata_json`, and `EvalResult.criteria_breakdown`)
   give schema flexibility where it's actually needed, without a second
   database. A document store earns its complexity when the *shape* of
   the data is genuinely unpredictable at write time across a whole
   collection — that's not the case here; each JSONB column has a known,
   bounded purpose.

2. **Vector search is the one place a second store might seem
   justified — and PostgreSQL handles it natively via `pgvector`.**
   `DocumentChunk.embedding` is a native `vector` column, queried with
   `cosine_distance()` directly in SQLAlchemy (see
   `app/rag/service.py`). No separate vector database, no second
   connection pool, no cross-database consistency problem.

3. **A single database means real transactional guarantees across the
   whole domain.** If a second database were introduced for the RAG
   side, a write that touches both a run's metadata and a newly
   ingested document could never be atomic across the two stores. For
   a platform whose entire pitch is auditability (permission
   snapshots, eval provenance, run history), that's a real cost, not
   just an implementation detail.

4. **Operational simplicity is a production concern, not a shortcut.**
   One database means one backup strategy, one migration tool, one
   connection pool to tune, one thing to monitor. "Build resilient,
   observable systems" (from the role's own requirements) is better
   served by removing a moving part than by adding one to demonstrate
   breadth.

The trade-off: PostgreSQL's `pgvector` extension, while solid, doesn't
match a dedicated vector database (Pinecone, Weaviate, Qdrant) at very
large scale or with advanced index tuning needs. For this project's
scope — and for most mid-size RAG workloads — that ceiling is well
above what's actually needed, and the operational savings are worth
more than the theoretical scale headroom.

## Provider abstraction: simulated-first, real-integration-proven

Every "external" dependency in this platform — the coding agent itself,
and the LLM judge — is built against an abstract interface
(`AgentProviderBase`, `EvaluatorBase`) with two implementations: a
**simulated** one (no API key, no network call, deterministic-enough
behavior) and a **real** one (actual Claude API calls).

This isn't a shortcut to avoid building the real integration — the real
`AnthropicAgentProvider` implements an actual bounded tool-calling agent
loop against Claude, including permission enforcement applied to the
model's own tool-call requests (see `enforce_tool_permission()` in
`app/agents/simulated.py`, shared by both providers). The simulated
provider exists so that:

- The entire platform (dispatch, live logging, evaluation, comparison,
  the whole frontend) is runnable, testable, and demoable with zero
  API keys and zero cost.
- The 27-test backend suite runs in about a second, with no network
  dependency, no flakiness from a real model's non-determinism, and no
  API cost per test run.
- Anyone evaluating this project doesn't need to provision credentials
  just to see it work end-to-end.

## Permission enforcement: snapshotting, not just checking

`AgentRun.allowed_tools` / `allowed_mcp_servers` are a **denormalized
snapshot** taken from a `PermissionPolicy` at dispatch time (see
`resolve_grant()` in `app/services/permission_service.py`), not a live
foreign-key lookup. This is deliberate: if a policy is edited after a
run has already been dispatched, that edit must never silently change
what the already-dispatched run was actually permitted to do. A run's
permission record is part of its audit trail and has to be immutable
once execution starts.

## Concurrency limiting: a plain counter, not `Semaphore._value`

`app/services/concurrency.py`'s `ConcurrencyLimiter` is a small,
explicit `asyncio.Lock`-guarded counter, not `asyncio.Semaphore` with a
non-blocking "try acquire" hacked in via its private `_value`
attribute (a pattern that shows up in more than a few real codebases).
Reaching into a private attribute of a standard-library class is
fragile — it's not a documented contract, and it can change between
Python versions. The explicit counter is a few more lines but has no
hidden coupling to CPython implementation details.

## Known scope cuts

Documented here explicitly, rather than left implicit, since knowing
what was deliberately left out is as informative as what was built:

- **Frontend types are hand-written, not generated from the OpenAPI
  schema.** `frontend/src/types/api.ts` mirrors the backend's Pydantic
  schemas manually. Generating them (e.g. via `openapi-typescript`)
  is a reasonable next step for a longer-lived project, cut here to
  keep the build pipeline simple for a project of this size.
- **Auth is a single shared admin API key**, not per-user accounts or
  OAuth. Real multi-tenant permission systems (which is what this
  project's `PermissionPolicy` model is *simulating* the shape of)
  would need actual user identity — this project demonstrates the
  policy/grant/audit pattern without building a full auth system
  around it.
- **The real Anthropic tool implementations are sandboxed/simulated**
  (`_execute_sandboxed_tool()` in `app/agents/anthropic_provider.py`),
  not real filesystem or shell access. The point of that provider is
  to prove the real agent-loop and permission-enforcement pattern
  end-to-end against a real model, not to ship an unrestricted
  code-execution agent.
- **Database migrations use `create_all()` at startup, not Alembic.**
  Fine for a demo/reference project; a production deployment would
  want versioned migrations.
