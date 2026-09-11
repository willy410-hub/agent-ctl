"""
Tests for compare_runs()'s aggregation logic.

Rather than exercising this through a real database (AgentRun/EvalResult
use Postgres-only ARRAY/JSONB columns that SQLite's dialect can't
compile, and pgvector isn't available outside Postgres at all), this
tests the service against a minimal fake session whose .get() and
.execute() return pre-built objects -- enough to verify the aggregation
math and verdict logic without needing a running Postgres instance.
"""
import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.enums import AgentProvider, EvalVerdict, RunStatus
from app.services.comparison_service import compare_runs


def _fake_run(run_id, provider=AgentProvider.SIMULATED, status=RunStatus.SUCCEEDED):
    run = MagicMock()
    run.id = run_id
    run.provider = provider
    run.status = status
    return run


def _fake_eval(score, verdict=EvalVerdict.PASS_):
    e = MagicMock()
    e.score = score
    e.verdict = verdict
    return e


class FakeSession:
    """Minimal stand-in for AsyncSession: enough for compare_runs()'s two query shapes."""

    def __init__(self, runs_by_id: dict, evals_by_run_id: dict):
        self._runs_by_id = runs_by_id
        self._evals_by_run_id = evals_by_run_id

    async def get(self, model, run_id):
        return self._runs_by_id.get(run_id)

    async def execute(self, stmt):
        # compare_runs() always queries EvalResult filtered by run_id;
        # extract the run_id from the compiled where-clause's bound param.
        run_id = stmt.compile().params["run_id_1"]
        result = MagicMock()
        result.scalars.return_value.all.return_value = self._evals_by_run_id.get(run_id, [])
        return result


@pytest.mark.asyncio
async def test_compare_runs_picks_the_higher_scoring_run():
    run_a_id, run_b_id = uuid.uuid4(), uuid.uuid4()
    session = FakeSession(
        runs_by_id={run_a_id: _fake_run(run_a_id), run_b_id: _fake_run(run_b_id)},
        evals_by_run_id={run_a_id: [_fake_eval(0.5)], run_b_id: [_fake_eval(0.9)]},
    )

    result = await compare_runs(session, [run_a_id, run_b_id])

    assert result.best_run_id == run_b_id
    assert len(result.rows) == 2


@pytest.mark.asyncio
async def test_compare_runs_verdict_is_fail_if_any_evaluator_failed():
    run_id = uuid.uuid4()
    session = FakeSession(
        runs_by_id={run_id: _fake_run(run_id)},
        evals_by_run_id={
            run_id: [_fake_eval(0.9, EvalVerdict.PASS_), _fake_eval(0.2, EvalVerdict.FAIL)]
        },
    )

    result = await compare_runs(session, [run_id])

    assert result.rows[0].verdict == EvalVerdict.FAIL


@pytest.mark.asyncio
async def test_compare_runs_skips_nonexistent_run_ids():
    run_id = uuid.uuid4()
    fake_id = uuid.uuid4()
    session = FakeSession(
        runs_by_id={run_id: _fake_run(run_id)},
        evals_by_run_id={run_id: [_fake_eval(0.8)]},
    )

    result = await compare_runs(session, [run_id, fake_id])

    assert len(result.rows) == 1


@pytest.mark.asyncio
async def test_compare_runs_average_score_is_computed_correctly():
    run_id = uuid.uuid4()
    session = FakeSession(
        runs_by_id={run_id: _fake_run(run_id)},
        evals_by_run_id={run_id: [_fake_eval(0.6), _fake_eval(1.0)]},
    )

    result = await compare_runs(session, [run_id])

    assert result.rows[0].average_score == pytest.approx(0.8)


@pytest.mark.asyncio
async def test_compare_runs_no_evals_gives_none_score_and_no_best():
    run_id = uuid.uuid4()
    session = FakeSession(runs_by_id={run_id: _fake_run(run_id)}, evals_by_run_id={})

    result = await compare_runs(session, [run_id])

    assert result.rows[0].average_score is None
    assert result.best_run_id is None
