import { useState } from "react";
import { api } from "../api/client";
import { useFetch } from "../hooks/useApi";
import type { RetrievedChunk } from "../types/api";

export function KnowledgeBasePage() {
  const { data: documents, refresh } = useFetch(api.listDocuments, []);
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [source, setSource] = useState("");
  const [query, setQuery] = useState("");
  const [queryResults, setQueryResults] = useState<RetrievedChunk[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleIngest(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api.createDocument({ title, content, source: source || undefined });
      setTitle("");
      setContent("");
      setSource("");
      refresh();
    } catch (err) {
      setError((err as Error).message);
    }
  }

  async function handleQuery(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const results = await api.queryKnowledgeBase(query);
      setQueryResults(results);
    } catch (err) {
      setError((err as Error).message);
    }
  }

  async function handleDelete(id: string) {
    await api.deleteDocument(id);
    refresh();
  }

  return (
    <div>
      <header style={{ marginBottom: 24 }}>
        <h1 style={{ fontSize: 20, fontWeight: 600, margin: 0 }}>Knowledge base</h1>
        <p style={{ color: "var(--text-dim)", marginTop: 4 }}>
          Documents chunked and embedded for retrieval-augmented context during agent runs.
        </p>
      </header>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24 }}>
        <section>
          <h2 style={{ fontSize: 13, textTransform: "uppercase", letterSpacing: 0.5, color: "var(--text-faint)" }}>
            Ingest a document
          </h2>
          <form onSubmit={handleIngest} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <input placeholder="Title" value={title} onChange={(e) => setTitle(e.target.value)} required />
            <input placeholder="Source (optional)" value={source} onChange={(e) => setSource(e.target.value)} />
            <textarea
              placeholder="Document content"
              value={content}
              onChange={(e) => setContent(e.target.value)}
              rows={6}
              required
            />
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
              Ingest
            </button>
          </form>

          <h2 style={{ fontSize: 13, textTransform: "uppercase", letterSpacing: 0.5, color: "var(--text-faint)", marginTop: 24 }}>
            Documents
          </h2>
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            {documents?.map((doc) => (
              <div
                key={doc.id}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  border: "1px solid var(--border)",
                  borderRadius: "var(--radius)",
                  padding: "8px 12px",
                  fontSize: 13,
                }}
              >
                <div>
                  {doc.title}
                  <span style={{ color: "var(--text-faint)", fontSize: 11, marginLeft: 8 }}>
                    {doc.chunk_count} chunks
                  </span>
                </div>
                <button
                  onClick={() => handleDelete(doc.id)}
                  style={{ background: "none", border: "none", color: "var(--status-fail)", fontSize: 12 }}
                >
                  delete
                </button>
              </div>
            ))}
          </div>
        </section>

        <section>
          <h2 style={{ fontSize: 13, textTransform: "uppercase", letterSpacing: 0.5, color: "var(--text-faint)" }}>
            Test retrieval
          </h2>
          <form onSubmit={handleQuery} style={{ display: "flex", gap: 8, marginBottom: 16 }}>
            <input
              placeholder="Query the knowledge base…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              style={{ flex: 1 }}
              required
            />
            <button
              type="submit"
              style={{
                background: "var(--bg-raised)",
                border: "1px solid var(--border-strong)",
                color: "var(--text)",
                borderRadius: "var(--radius)",
                padding: "8px 14px",
                fontSize: 13,
              }}
            >
              Search
            </button>
          </form>

          {queryResults && (
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {queryResults.length === 0 && (
                <p style={{ color: "var(--text-faint)", fontSize: 13 }}>No matches.</p>
              )}
              {queryResults.map((chunk) => (
                <div
                  key={chunk.chunk_id}
                  style={{ border: "1px solid var(--border)", borderRadius: "var(--radius)", padding: 10 }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
                    <span style={{ fontFamily: "var(--font-mono)", fontSize: 11, color: "var(--accent)" }}>
                      {chunk.document_title}
                    </span>
                    <span style={{ fontFamily: "var(--font-mono)", fontSize: 11, color: "var(--text-faint)" }}>
                      {chunk.similarity.toFixed(3)}
                    </span>
                  </div>
                  <div style={{ fontSize: 12, color: "var(--text-dim)" }}>{chunk.content}</div>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      {error && <p style={{ color: "var(--status-fail)", marginTop: 16 }}>{error}</p>}
    </div>
  );
}
