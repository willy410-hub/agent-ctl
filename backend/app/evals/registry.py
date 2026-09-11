"""Eval registry: the fixed set of evaluators run against every completed AgentRun."""
from app.evals.base import EvaluatorBase
from app.evals.llm_judge import LLMJudgeEvaluator
from app.evals.rule_based import RuleBasedEvaluator

ALL_EVALUATORS: list[EvaluatorBase] = [
    RuleBasedEvaluator(),
    LLMJudgeEvaluator(),
]
