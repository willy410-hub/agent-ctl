import { Link } from "react-router-dom";
import { api } from "../api/client";
import { usePolling } from "../hooks/useApi";
import { StatusBadge } from "../components/StatusBadge";
import type { AgentRun } from "../types/api";

function isRunListSettled(runs: AgentRun[]): boolean {
  return !runs.some((r) => r.status === "queued" || r.status === "running");
}

export function RunsPage() {
  const { data: runs, error, loading } = usePolling(api.listRuns, 2000, isRunListSettled, []);

  return (
    <div>
      <header style={{ marginBottom: 24 }}>
        <h1 style={{ fontSize: 20, fontWeight: 600, margin: 0 }}>Agent runs</h1>
        <p style={{ color: "var(--text-dim)", marginTop: 4 }}>
          Every task dispatched to an agent provider, with its live status and eval outcome.
        </p>
      </header>

      {loading && !runs && <p style={{ color: "var(--text-dim)" }}>Loading runs…</p>}
      {error && <p style={{ color: "var(--status-fail)" }}>{error}</p>}

      {runs && runs.length === 0 && (
        <div
          style={{
            border: "1px dashed var(--border-strong)",
            borderRadius: "var(--radius)",
            padding: 32,
            textAlign: "center",
            color: "var(--text-dim)",
          }}
        >
          No runs yet. <Link to="/new" style={{ color: "var(--accent)" }}>Dispatch your first run</Link>.
        </div>
      )}

      {runs && runs.length > 0 && (
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
          <thead>
            <tr style={{ textAlign: "left", color: "var(--text-faint)", fontSize: 11, textTransform: "uppercase" }}>
              <th style={{ padding: "8px 10px", fontWeight: 500 }}>Task</th>
              <th style={{ padding: "8px 10px", fontWeight: 500 }}>Provider</th>
              <th style={{ padding: "8px 10px", fontWeight: 500 }}>Status</th>
              <th style={{ padding: "8px 10px", fontWeight: 500 }}>Dispatched</th>
            </tr>
          </thead>
          <tbody>
            {runs.map((run) => (
              <tr key={run.id} style={{ borderTop: "1px solid var(--border)" }}>
                <td style={{ padding: "10px" }}>
                  <Link to={`/runs/${run.id}`} style={{ color: "var(--text)" }}>
                    {run.task_description.length > 70
                      ? run.task_description.slice(0, 70) + "…"
                      : run.task_description}
                  </Link>
                </td>
                <td style={{ padding: "10px", fontFamily: "var(--font-mono)", color: "var(--text-dim)" }}>
                  {run.provider}
                </td>
                <td style={{ padding: "10px" }}>
                  <StatusBadge status={run.status} />
                </td>
                <td style={{ padding: "10px", color: "var(--text-faint)", fontFamily: "var(--font-mono)", fontSize: 12 }}>
                  {new Date(run.created_at).toLocaleString()}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
