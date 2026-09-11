// Mirrors backend/app/models/enums.py and backend/app/schemas/*.py.
// Kept in sync manually — see docs/architecture.md for why this project
// doesn't generate these from the OpenAPI schema (a reasonable next step,
// noted there as a deliberate scope cut rather than an oversight).

export type RunStatus =
  | "queued"
  | "running"
  | "succeeded"
  | "failed"
  | "denied"
  | "timed_out";

export type StepKind = "thought" | "tool_call" | "tool_result" | "output" | "error";

export type AgentProvider = "simulated" | "anthropic";

export type EvalVerdict = "pass" | "fail" | "error";

export interface PermissionPolicy {
  id: string;
  name: string;
  description: string | null;
  allowed_tools: string[];
  allowed_mcp_servers: string[];
  created_at: string;
}

export interface AgentRunStepData {
  id: string;
  sequence: number;
  kind: StepKind;
  content: string;
  tool_name: string | null;
  payload: Record<string, unknown>;
  created_at: string;
}

export interface AgentRun {
  id: string;
  task_description: string;
  provider: AgentProvider;
  allowed_tools: string[];
  allowed_mcp_servers: string[];
  status: RunStatus;
  error_message: string | null;
  final_output: string | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
}

export interface AgentRunDetail extends AgentRun {
  steps: AgentRunStepData[];
}

export interface EvalResultData {
  id: string;
  run_id: string;
  evaluator_name: string;
  verdict: EvalVerdict;
  score: number;
  reasoning: string;
  criteria_breakdown: Record<string, unknown>;
  created_at: string;
}

export interface ComparisonRow {
  run_id: string;
  provider: string;
  status: string;
  average_score: number | null;
  verdict: EvalVerdict | null;
}

export interface ComparisonResult {
  rows: ComparisonRow[];
  best_run_id: string | null;
}

export interface KnowledgeDocument {
  id: string;
  title: string;
  source: string | null;
  created_at: string;
  chunk_count: number;
}

export interface RetrievedChunk {
  chunk_id: string;
  document_id: string;
  document_title: string;
  content: string;
  similarity: number;
}
