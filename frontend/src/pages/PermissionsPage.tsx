import { useState } from "react";
import { api } from "../api/client";
import { useFetch } from "../hooks/useApi";

export function PermissionsPage() {
  const { data: policies, refresh } = useFetch(api.listPolicies, []);
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [toolsInput, setToolsInput] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api.createPolicy({
        name,
        description,
        allowed_tools: toolsInput.split(",").map((t) => t.trim()).filter(Boolean),
        allowed_mcp_servers: [],
      });
      setName("");
      setDescription("");
      setToolsInput("");
      setShowForm(false);
      refresh();
    } catch (err) {
      setError((err as Error).message);
    }
  }

  return (
    <div>
      <header style={{ marginBottom: 24, display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
        <div>
          <h1 style={{ fontSize: 20, fontWeight: 600, margin: 0 }}>Permission policies</h1>
          <p style={{ color: "var(--text-dim)", marginTop: 4 }}>
            Named, reusable tool and MCP-server grants. Each run is dispatched under exactly one policy.
          </p>
        </div>
        <button
          onClick={() => setShowForm((v) => !v)}
          style={{
            background: "var(--bg-raised)",
            border: "1px solid var(--border-strong)",
            color: "var(--text)",
            borderRadius: "var(--radius)",
            padding: "8px 14px",
            fontSize: 13,
          }}
        >
          {showForm ? "Cancel" : "New policy"}
        </button>
      </header>

      {showForm && (
        <form
          onSubmit={handleCreate}
          style={{
            border: "1px solid var(--border)",
            borderRadius: "var(--radius)",
            padding: 16,
            marginBottom: 24,
            display: "flex",
            flexDirection: "column",
            gap: 12,
          }}
        >
          <input placeholder="Policy name (e.g. staging-deploy)" value={name} onChange={(e) => setName(e.target.value)} required />
          <input placeholder="Description" value={description} onChange={(e) => setDescription(e.target.value)} />
          <input
            placeholder="Allowed tools, comma-separated (e.g. read_file, run_tests)"
            value={toolsInput}
            onChange={(e) => setToolsInput(e.target.value)}
          />
          {error && <p style={{ color: "var(--status-fail)", fontSize: 12, margin: 0 }}>{error}</p>}
          <button
            type="submit"
            style={{
              alignSelf: "flex-start",
              background: "var(--accent)",
              color: "#1a1400",
              fontWeight: 600,
              border: "none",
              borderRadius: "var(--radius)",
              padding: "8px 16px",
            }}
          >
            Create policy
          </button>
        </form>
      )}

      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        {policies?.map((policy) => (
          <div
            key={policy.id}
            style={{ border: "1px solid var(--border)", borderRadius: "var(--radius)", padding: 14 }}
          >
            <div style={{ fontFamily: "var(--font-mono)", fontWeight: 600, fontSize: 13, marginBottom: 4 }}>
              {policy.name}
            </div>
            {policy.description && (
              <div style={{ fontSize: 12, color: "var(--text-dim)", marginBottom: 8 }}>{policy.description}</div>
            )}
            <div style={{ fontSize: 11, fontFamily: "var(--font-mono)", color: "var(--text-faint)" }}>
              tools: {policy.allowed_tools.length ? policy.allowed_tools.join(", ") : "(none)"}
              {policy.allowed_mcp_servers.length > 0 && (
                <> · mcp: {policy.allowed_mcp_servers.join(", ")}</>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
