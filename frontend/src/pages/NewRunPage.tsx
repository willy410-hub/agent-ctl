import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { useFetch } from "../hooks/useApi";

export function NewRunPage() {
  const navigate = useNavigate();
  const { data: policies } = useFetch(api.listPolicies, []);

  const [taskDescription, setTaskDescription] = useState("");
  const [provider, setProvider] = useState<"simulated" | "anthropic">("simulated");
  const [policyName, setPolicyName] = useState("");
  const [useKnowledgeBase, setUseKnowledgeBase] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const selectedPolicy = policies?.find((p) => p.name === policyName);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!policyName) {
      setError("Choose a permission policy before dispatching.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const run = await api.dispatchRun({
        task_description: taskDescription,
        provider,
        permission_policy_name: policyName,
        use_knowledge_base: useKnowledgeBase,
      });
      navigate(`/runs/${run.id}`);
    } catch (err) {
      setError((err as Error).message);
      setSubmitting(false);
    }
  }

  return (
    <div style={{ maxWidth: 560 }}>
      <header style={{ marginBottom: 24 }}>
        <h1 style={{ fontSize: 20, fontWeight: 600, margin: 0 }}>Dispatch a run</h1>
        <p style={{ color: "var(--text-dim)", marginTop: 4 }}>
          Describe the task, choose a provider and a permission policy, then dispatch.
        </p>
      </header>

      <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 18 }}>
        <Field label="Task description">
          <textarea
            required
            rows={4}
            value={taskDescription}
            onChange={(e) => setTaskDescription(e.target.value)}
            placeholder="e.g. Fix the null-pointer bug in the login handler and verify with tests."
            style={{ width: "100%", resize: "vertical" }}
          />
        </Field>

        <Field label="Provider">
          <select value={provider} onChange={(e) => setProvider(e.target.value as typeof provider)}>
            <option value="simulated">simulated — no API key required</option>
            <option value="anthropic">anthropic — real Claude API, requires a configured key</option>
          </select>
        </Field>

        <Field label="Permission policy">
          <select value={policyName} onChange={(e) => setPolicyName(e.target.value)} required>
            <option value="">Choose a policy…</option>
            {policies?.map((p) => (
              <option key={p.id} value={p.name}>
                {p.name}
              </option>
            ))}
          </select>
          {selectedPolicy && (
            <div style={{ marginTop: 8, fontSize: 12, color: "var(--text-dim)" }}>
              {selectedPolicy.description}
              <div style={{ marginTop: 6, fontFamily: "var(--font-mono)", color: "var(--text-faint)" }}>
                tools: {selectedPolicy.allowed_tools.length ? selectedPolicy.allowed_tools.join(", ") : "(none)"}
              </div>
            </div>
          )}
        </Field>

        <label style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 13 }}>
          <input
            type="checkbox"
            checked={useKnowledgeBase}
            onChange={(e) => setUseKnowledgeBase(e.target.checked)}
          />
          Retrieve knowledge-base context before dispatching
        </label>

        {error && <p style={{ color: "var(--status-fail)", fontSize: 13 }}>{error}</p>}

        <button
          type="submit"
          disabled={submitting}
          style={{
            alignSelf: "flex-start",
            background: "var(--accent)",
            color: "#1a1400",
            fontWeight: 600,
            border: "none",
            borderRadius: "var(--radius)",
            padding: "10px 20px",
            opacity: submitting ? 0.6 : 1,
          }}
        >
          {submitting ? "Dispatching…" : "Dispatch run"}
        </button>
      </form>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label style={{ display: "flex", flexDirection: "column", gap: 6, fontSize: 13 }}>
      <span style={{ color: "var(--text-dim)" }}>{label}</span>
      {children}
    </label>
  );
}
