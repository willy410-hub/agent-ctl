import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import { api, streamRunLogs } from "../api/client";
import { useFetch } from "../hooks/useApi";
import { StatusBadge, VerdictBadge } from "../components/StatusBadge";
import type { AgentRunStepData, EvalResultData } from "../types/api";

const KIND_COLOR: Record<string, string> = {
  thought: "var(--text-dim)",
  tool_call: "var(--accent)",
  tool_result: "var(--status-pass)",
  output: "var(--text)",
  error: "var(--status-fail)",
};

export function RunDetailPage() {
  const { runId } = useParams<{ runId: string }>();
  const { data: run, error, refresh } = useFetch(() => api.getRun(runId!), [runId]);
  const [liveSteps, setLiveSteps] = useState<Partial<AgentRunStepData>[]>([]);
  const [evals, setEvals] = useState<EvalResultData[] | null>(null);
  const logEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!runId) return;
    setLiveSteps([]);

    const stop = streamRunLogs(
      runId,
      (step) => setLiveSteps((prev) => [...prev, step]),
      () => {
        refresh();
        api.getRunEvals(runId).then(setEvals).catch(() => setEvals([]));
      },
      () => {
        /* stream closed or errored — the polled run status is the fallback source of truth */
      },
    );
    return stop;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [runId]);

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [liveSteps]);

  if (error) return <p style={{ color: "var(--status-fail)" }}>{error}</p>;
  if (!run) return <p style={{ color: "var(--text-dim)" }}>Loading…</p>;

  // Prefer persisted steps once available; fall back to the live stream buffer
  // while the run is still in flight and the detail hasn't been refreshed yet.
  const steps = run.steps.length > 0 ? run.steps : liveSteps;

  return (
    <div>
      <header style={{ marginBottom: 20 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 6 }}>
          <StatusBadge status={run.status} />
          <span style={{ fontFamily: "var(--font-mono)", fontSize: 12, color: "var(--text-faint)" }}>
            {run.provider} · {run.id.slice(0, 8)}
          </span>
        </div>
        <h1 style={{ fontSize: 18, fontWeight: 600, margin: 0 }}>{run.task_description}</h1>
      </header>

      {run.allowed_tools.length > 0 && (
        <div style={{ marginBottom: 20, fontSize: 12, color: "var(--text-faint)", fontFamily: "var(--font-mono)" }}>
          granted tools: {run.allowed_tools.join(", ")}
        </div>
      )}

      <section
        style={{
          background: "var(--bg-inset)",
          border: "1px solid var(--border)",
          borderRadius: "var(--radius)",
          padding: 16,
          marginBottom: 20,
          maxHeight: 420,
          overflowY: "auto",
          fontFamily: "var(--font-mono)",
          fontSize: 12.5,
        }}
      >
        {steps.length === 0 && <div style={{ color: "var(--text-faint)" }}>Waiting for the run to start…</div>}
        {steps.map((step, i) => (
          <div key={step.id ?? i} style={{ marginBottom: 8, display: "flex", gap: 10 }}>
            <span style={{ color: "var(--text-faint)", flexShrink: 0 }}>
              {String(step.sequence ?? i + 1).padStart(2, "0")}
            </span>
            <span style={{ color: KIND_COLOR[step.kind ?? "thought"], flexShrink: 0, width: 90 }}>
              [{step.kind}]
            </span>
            {step.tool_name && <span style={{ color: "var(--accent)", flexShrink: 0 }}>{step.tool_name}:</span>}
            <span style={{ color: "var(--text)", whiteSpace: "pre-wrap" }}>{step.content}</span>
          </div>
        ))}
        <div ref={logEndRef} />
      </section>

      {run.final_output && (
        <section style={{ marginBottom: 20 }}>
          <h2 style={{ fontSize: 13, textTransform: "uppercase", letterSpacing: 0.5, color: "var(--text-faint)" }}>
            Final output
          </h2>
          <div
            style={{
              background: "var(--bg-raised)",
              border: "1px solid var(--border)",
              borderRadius: "var(--radius)",
              padding: 14,
              whiteSpace: "pre-wrap",
              fontSize: 13,
            }}
          >
            {run.final_output}
          </div>
        </section>
      )}

      {run.error_message && (
        <section style={{ marginBottom: 20 }}>
          <h2 style={{ fontSize: 13, textTransform: "uppercase", letterSpacing: 0.5, color: "var(--status-fail)" }}>
            Error
          </h2>
          <div style={{ color: "var(--status-fail)", fontSize: 13 }}>{run.error_message}</div>
        </section>
      )}

      {evals && evals.length > 0 && (
        <section>
          <h2 style={{ fontSize: 13, textTransform: "uppercase", letterSpacing: 0.5, color: "var(--text-faint)" }}>
            Evaluation results
          </h2>
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {evals.map((e) => (
              <div
                key={e.id}
                style={{
                  border: "1px solid var(--border)",
                  borderRadius: "var(--radius)",
                  padding: 12,
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "flex-start",
                  gap: 16,
                }}
              >
                <div>
                  <div style={{ fontFamily: "var(--font-mono)", fontSize: 12, marginBottom: 4 }}>
                    {e.evaluator_name}
                  </div>
                  <div style={{ fontSize: 12, color: "var(--text-dim)" }}>{e.reasoning}</div>
                </div>
                <div style={{ textAlign: "right", flexShrink: 0 }}>
                  <VerdictBadge verdict={e.verdict} />
                  <div style={{ fontFamily: "var(--font-mono)", fontSize: 12, color: "var(--text-dim)", marginTop: 4 }}>
                    {e.score.toFixed(2)}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
