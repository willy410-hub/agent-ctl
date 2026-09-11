"""
Rule-based evaluator: fast, deterministic, zero-cost checks.

A realistic production eval pipeline runs cheap rule-based checks
first (did the run even produce output? did any tool report a
failure?) before spending money on an LLM judge. This evaluator
implements that first tier.
"""
from app.evals.base import EvalOutcome, EvaluatorBase, RunTranscript
from app.models.enums import EvalVerdict


class RuleBasedEvaluator(EvaluatorBase):
    """Deterministic checks: output presence, length sanity, tool-failure detection."""

    name = "rule_based"

    async def evaluate(self, transcript: RunTranscript) -> EvalOutcome:
        criteria: dict[str, bool] = {}

        criteria["has_final_output"] = bool(transcript.final_output and transcript.final_output.strip())
        criteria["no_tool_failures"] = not transcript.had_tool_failure
        criteria["output_not_trivially_short"] = bool(
            transcript.final_output and len(transcript.final_output.strip()) >= 20
        )

        passed_count = sum(criteria.values())
        score = passed_count / len(criteria)

        if not criteria["has_final_output"]:
            verdict = EvalVerdict.FAIL
            reasoning = "The run produced no final output."
        elif transcript.had_tool_failure:
            verdict = EvalVerdict.FAIL
            reasoning = "One or more tool calls reported a failure during execution."
        elif not criteria["output_not_trivially_short"]:
            verdict = EvalVerdict.FAIL
            reasoning = "The final output is too short to be a meaningful result."
        else:
            verdict = EvalVerdict.PASS_
            reasoning = "Output present, no tool failures detected, output length is reasonable."

        return EvalOutcome(
            verdict=verdict, score=score, reasoning=reasoning, criteria_breakdown=criteria
        )
