import pytest

from app.evals.base import RunTranscript
from app.evals.rule_based import RuleBasedEvaluator
from app.evals.llm_judge import LLMJudgeEvaluator
from app.models.enums import EvalVerdict


def _transcript(final_output="A solid, detailed final output describing the fix.", had_tool_failure=False):
    return RunTranscript(
        task_description="Fix the bug",
        final_output=final_output,
        step_summaries=["[thought] planning", "[tool_call] read_file", "[output] done"],
        had_tool_failure=had_tool_failure,
    )


@pytest.mark.asyncio
async def test_rule_based_passes_clean_transcript():
    evaluator = RuleBasedEvaluator()
    outcome = await evaluator.evaluate(_transcript())

    assert outcome.verdict == EvalVerdict.PASS_
    assert outcome.score == 1.0


@pytest.mark.asyncio
async def test_rule_based_fails_on_missing_output():
    evaluator = RuleBasedEvaluator()
    outcome = await evaluator.evaluate(_transcript(final_output=None))

    assert outcome.verdict == EvalVerdict.FAIL
    assert outcome.criteria_breakdown["has_final_output"] is False


@pytest.mark.asyncio
async def test_rule_based_fails_on_tool_failure():
    evaluator = RuleBasedEvaluator()
    outcome = await evaluator.evaluate(_transcript(had_tool_failure=True))

    assert outcome.verdict == EvalVerdict.FAIL


@pytest.mark.asyncio
async def test_rule_based_fails_on_trivially_short_output():
    evaluator = RuleBasedEvaluator()
    outcome = await evaluator.evaluate(_transcript(final_output="ok"))

    assert outcome.verdict == EvalVerdict.FAIL
    assert outcome.criteria_breakdown["output_not_trivially_short"] is False


@pytest.mark.asyncio
async def test_llm_judge_simulated_scores_higher_for_clean_transcript():
    evaluator = LLMJudgeEvaluator()

    clean_outcome = await evaluator.evaluate(_transcript())
    failed_outcome = await evaluator.evaluate(_transcript(had_tool_failure=True))

    assert clean_outcome.score > failed_outcome.score


@pytest.mark.asyncio
async def test_llm_judge_simulated_fails_when_no_output():
    evaluator = LLMJudgeEvaluator()
    outcome = await evaluator.evaluate(_transcript(final_output=None))

    assert outcome.verdict == EvalVerdict.FAIL
