import type { RunStatus, EvalVerdict } from "../types/api";

const STATUS_COLOR: Record<RunStatus, string> = {
  queued: "var(--status-queued)",
  running: "var(--status-running)",
  succeeded: "var(--status-pass)",
  failed: "var(--status-fail)",
  denied: "var(--status-denied)",
  timed_out: "var(--status-fail)",
};

const VERDICT_COLOR: Record<EvalVerdict, string> = {
  pass: "var(--status-pass)",
  fail: "var(--status-fail)",
  error: "var(--status-denied)",
};

export function StatusBadge({ status }: { status: RunStatus }) {
  return (
    <span
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 6,
        fontFamily: "var(--font-mono)",
        fontSize: 12,
        color: STATUS_COLOR[status],
      }}
    >
      <span
        style={{
          width: 7,
          height: 7,
          borderRadius: "50%",
          background: STATUS_COLOR[status],
          flexShrink: 0,
        }}
      />
      {status.replace("_", " ")}
    </span>
  );
}

export function VerdictBadge({ verdict }: { verdict: EvalVerdict | null }) {
  if (!verdict) {
    return <span style={{ color: "var(--text-faint)", fontFamily: "var(--font-mono)", fontSize: 12 }}>—</span>;
  }
  return (
    <span
      style={{
        fontFamily: "var(--font-mono)",
        fontSize: 12,
        fontWeight: 600,
        color: VERDICT_COLOR[verdict],
        textTransform: "uppercase",
        letterSpacing: 0.4,
      }}
    >
      {verdict}
    </span>
  );
}
