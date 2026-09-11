"""
LLM-as-a-Judge evaluator.

In "simulated" mode, scores heuristically from the transcript shape
(no LLM call) so the platform's eval layer is fully exercisable with
zero API keys, exactly like the simulated agent provider. In
"anthropic" mode, sends the transcript to Claude with a structured
JSON-output prompt and parses a real judgment — the second half of the
project's "you can do the real integration" proof point, alongside the
real agent provider.
"""
import json

from app.core.config import get_settings
from app.core.exceptions import MissingAPIKeyError
from app.core.logging import get_logger
from app.evals.base import EvalOutcome, EvaluatorBase, RunTranscript
from app.models.enums import EvalVerdict

logger = get_logger(__name__)

_JUDGE_SYSTEM_PROMPT = """You are an impartial code-review judge evaluating a coding agent's completed task.

Score the agent's final output against its assigned task on three criteria:
- task_completion: did the output actually address the task?
- clarity: is the output well-explained and easy to follow?
- reliability: did the execution trace show any failures or concerning steps?

Return ONLY a JSON object with this exact schema:
{
  "verdict": "pass" or "fail",
  "score": float between 0.0 and 1.0,
  "reasoning": "concise explanation",
  "criteria_breakdown": {"task_completion": float, "clarity": float, "reliability": float}
}
"""


class LLMJudgeEvaluator(EvaluatorBase):
    """Scores a run's transcript using either a heuristic simulation or a real Claude judge."""

    name = "llm_judge"

    async def evaluate(self, transcript: RunTranscript) -> EvalOutcome:
        settings = get_settings()
        if settings.eval_provider == "anthropic":
            return await self._evaluate_with_anthropic(transcript)
        return self._evaluate_simulated(transcript)

    def _evaluate_simulated(self, transcript: RunTranscript) -> EvalOutcome:
        """Heuristic scoring — no LLM call, deterministic enough to demo the eval flow."""
        task_completion = 0.9 if transcript.final_output else 0.1
        clarity = min(1.0, len(transcript.final_output or "") / 200) if transcript.final_output else 0.0
        reliability = 0.3 if transcript.had_tool_failure else 0.95

        score = round((task_completion + clarity + reliability) / 3, 2)
        verdict = EvalVerdict.PASS_ if score >= get_settings().eval_pass_threshold else EvalVerdict.FAIL

        reasoning = (
            f"[simulated judge] task_completion={task_completion:.2f}, "
            f"clarity={clarity:.2f}, reliability={reliability:.2f}."
        )
        if transcript.had_tool_failure:
            reasoning += " Execution trace contained a tool failure."

        return EvalOutcome(
            verdict=verdict,
            score=score,
            reasoning=reasoning,
            criteria_breakdown={
                "task_completion": task_completion,
                "clarity": clarity,
                "reliability": reliability,
            },
        )

    async def _evaluate_with_anthropic(self, transcript: RunTranscript) -> EvalOutcome:
        settings = get_settings()
        if not settings.anthropic_api_key:
            raise MissingAPIKeyError("anthropic")

        from anthropic import AsyncAnthropic

        client = AsyncAnthropic(api_key=settings.anthropic_api_key)

        trace_text = "\n".join(f"- {s}" for s in transcript.step_summaries)
        user_content = (
            f"Task: {transcript.task_description}\n\n"
            f"Execution trace:\n{trace_text}\n\n"
            f"Final output:\n{transcript.final_output or '(no output produced)'}"
        )

        try:
            response = await client.messages.create(
                model="claude-opus-4-1",
                max_tokens=512,
                system=_JUDGE_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_content}],
            )
            text = "".join(b.text for b in response.content if b.type == "text")
            data = json.loads(text)
            return EvalOutcome(
                verdict=EvalVerdict.PASS_ if data["verdict"] == "pass" else EvalVerdict.FAIL,
                score=float(data["score"]),
                reasoning=data["reasoning"],
                criteria_breakdown=data.get("criteria_breakdown", {}),
            )
        except Exception as exc:
            logger.warning("LLM judge evaluation failed: %s", exc)
            return EvalOutcome(
                verdict=EvalVerdict.ERROR,
                score=0.0,
                reasoning=f"Evaluation failed: {exc}",
            )
