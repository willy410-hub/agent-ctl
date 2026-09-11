import type {
  AgentRun,
  AgentRunDetail,
  ComparisonResult,
  EvalResultData,
  KnowledgeDocument,
  PermissionPolicy,
  RetrievedChunk,
  StepKind,
} from "../types/api";

const BASE_URL = "";

// The admin key gates writes (creating policies/documents). In a real
// deployment this would come from an authenticated session, not a
// hardcoded dev default — see docs/architecture.md's security notes.
const ADMIN_API_KEY =
  (import.meta.env.VITE_ADMIN_API_KEY as string | undefined) ?? "dev-admin-key-change-me";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  });

  if (!response.ok) {
    const body = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(body.detail ?? `Request failed: ${response.status}`);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

function withAdminKey(headers: HeadersInit = {}): HeadersInit {
  return { ...headers, "X-API-Key": ADMIN_API_KEY };
}

export const api = {
  // --- Permission policies ---
  listPolicies: () => request<PermissionPolicy[]>("/v1/permission-policies"),
  createPolicy: (payload: {
    name: string;
    description?: string;
    allowed_tools: string[];
    allowed_mcp_servers: string[];
  }) =>
    request<PermissionPolicy>("/v1/permission-policies", {
      method: "POST",
      headers: withAdminKey(),
      body: JSON.stringify(payload),
    }),

  // --- Runs ---
  listRuns: () => request<AgentRun[]>("/v1/runs"),
  getRun: (runId: string) => request<AgentRunDetail>(`/v1/runs/${runId}`),
  dispatchRun: (payload: {
    task_description: string;
    provider: "simulated" | "anthropic";
    permission_policy_name: string;
    use_knowledge_base: boolean;
  }) =>
    request<AgentRun>("/v1/runs", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // --- Evals ---
  getRunEvals: (runId: string) => request<EvalResultData[]>(`/v1/runs/${runId}/evals`),
  compareRuns: (runIds: string[]) =>
    request<ComparisonResult>("/v1/compare", {
      method: "POST",
      body: JSON.stringify({ run_ids: runIds }),
    }),

  // --- RAG ---
  listDocuments: () => request<KnowledgeDocument[]>("/v1/knowledge/documents"),
  createDocument: (payload: { title: string; content: string; source?: string }) =>
    request<KnowledgeDocument>("/v1/knowledge/documents", {
      method: "POST",
      headers: withAdminKey(),
      body: JSON.stringify(payload),
    }),
  deleteDocument: (documentId: string) =>
    request<void>(`/v1/knowledge/documents/${documentId}`, {
      method: "DELETE",
      headers: withAdminKey(),
    }),
  queryKnowledgeBase: (query: string, topK?: number) =>
    request<RetrievedChunk[]>("/v1/knowledge/query", {
      method: "POST",
      body: JSON.stringify({ query, top_k: topK }),
    }),
};

export function streamRunLogs(
  runId: string,
  onStep: (data: { sequence: number; kind: StepKind; content: string; tool_name: string | null }) => void,
  onDone: (status: string) => void,
  onError: (message: string) => void,
): () => void {
  const source = new EventSource(`${BASE_URL}/v1/runs/${runId}/stream`);

  source.addEventListener("step", (event) => {
    onStep(JSON.parse((event as MessageEvent).data));
  });
  source.addEventListener("done", (event) => {
    const data = JSON.parse((event as MessageEvent).data);
    onDone(data.status);
    source.close();
  });
  source.addEventListener("error", (event) => {
    const messageEvent = event as MessageEvent;
    if (messageEvent.data) {
      const data = JSON.parse(messageEvent.data);
      onError(data.detail ?? "Stream error");
    } else {
      onError("Connection to live log stream lost.");
    }
    source.close();
  });

  return () => source.close();
}
