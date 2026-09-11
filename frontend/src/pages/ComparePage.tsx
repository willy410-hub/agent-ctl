import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { useFetch } from "../hooks/useApi";
import { VerdictBadge } from "../components/StatusBadge";
import type { ComparisonResult } from "../types/api";

export function ComparePage() {
  const { data: runs } = useFetch(api.listRuns, []);
  const [selected, setSelected] = useState<string[]>([]);
  const [result, setResult] = useState<ComparisonResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  function toggle(id: string) {
    setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  }

  async function handleCompare() {
    setError(null);
    try {
      const res = await api.compareRuns(selected);
      setResult(res);
    } catch (err) {
      setError((err as Error).message);
    }
  }

  const completedRuns = runs?.filter((r) => r.status === "succeeded" || r.status === "failed") ?? [];

  return (
    <div>
      <header style={{ marginBottom: 24 }}>
        <h1 style={{ fontSize: 20, fontWeight: 600, margin: 0 }}>Compare runs</h1>
        <p style={{ color: "var(--text-dim)", marginTop: 4 }}>
          Pick two or more completed runs to compare their evaluation scores side by side.
        </p>
      </header>

      <div style={{ display: "flex", flexDirection: "column", gap: 6, marginBottom: 20 }}>
        {completedRuns.map((run) => (
          <label
            key={run.id}
            style={{
              display: "flex",
              alignItems: "center",
              gap: 10,
              padding: "8px 10px",
              border: "1px solid var(--border)",
              borderRadius: "var(--radius)",
              fontSize: 13,
            }}
          >
            <input type="checkbox" checked={selected.includes(run.id)} onChange={() => toggle(run.id)} />
            <span style={{ flex: 1 }}>{run.task_description.slice(0, 80)}</span>
            <span style={{ fontFamily: "var(--font-mono)", fontSize: 11, color: "var(--text-faint)" }}>
              {run.provider}
            </span>
          </label>
        ))}
      </div>

      <button
        onClick={handleCompare}
        disabled={selected.length < 2}
        style={{
          background: selected.length < 2 ? "var(--bg-raised)" : "var(--accent)",
          color: selected.length < 2 ? "var(--text-faint)" : "#1a1400",
          fontWeight: 600,
          border: "none",
          borderRadius: "var(--radius)",
          padding: "10px 20px",
          marginBottom: 24,
        }}
      >
        Compare selected ({selected.length})
      </button>

      {error && <p style={{ color: "var(--status-fail)" }}>{error}</p>}

      {result && (
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
          <thead>
            <tr style={{ textAlign: "left", color: "var(--text-faint)", fontSize: 11, textTransform: "uppercase" }}>
              <th style={{ padding: "8px 10px" }}>Run</th>
              <th style={{ padding: "8px 10px" }}>Provider</th>
              <th style={{ padding: "8px 10px" }}>Avg score</th>
              <th style={{ padding: "8px 10px" }}>Verdict</th>
            </tr>
          </thead>
          <tbody>
            {result.rows.map((row) => (
              <tr
                key={row.run_id}
                style={{
                  borderTop: "1px solid var(--border)",
                  background: row.run_id === result.best_run_id ? "var(--accent-dim)" : "transparent",
                }}
              >
                <td style={{ padding: "10px" }}>
                  <Link to={`/runs/${row.run_id}`} style={{ color: "var(--text)" }}>
                    {row.run_id.slice(0, 8)}
                    {row.run_id === result.best_run_id && (
                      <span style={{ color: "var(--accent)", marginLeft: 8, fontSize: 11 }}>best</span>
                    )}
                  </Link>
                </td>
                <td style={{ padding: "10px", fontFamily: "var(--font-mono)", color: "var(--text-dim)" }}>
                  {row.provider}
                </td>
                <td style={{ padding: "10px", fontFamily: "var(--font-mono)" }}>
                  {row.average_score !== null ? row.average_score.toFixed(2) : "—"}
                </td>
                <td style={{ padding: "10px" }}>
                  <VerdictBadge verdict={row.verdict} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
