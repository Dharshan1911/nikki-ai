const API_BASE = import.meta.env.VITE_API_URL || "";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail));
  }
  return res.json();
}

export const api = {
  health: () => request<{ status: string }>("/health"),

  runAgent: (message: string, conversationId?: string, preferredAgent?: string) =>
    request<import("../types").AgentRunResponse>("/api/v1/orchestrator/run", {
      method: "POST",
      body: JSON.stringify({
        message,
        conversation_id: conversationId,
        preferred_agent: preferredAgent,
      }),
    }),

  getTask: (id: string) =>
    request<import("../types").AgentTask>(`/api/v1/orchestrator/tasks/${id}`),

  listConversations: () =>
    request<import("../types").Conversation[]>("/api/v1/conversations"),

  systemMetrics: () =>
    request<import("../types").SystemMetrics>("/api/v1/linux/system/metrics"),

  listApprovals: () =>
    request<import("../types").Approval[]>("/api/v1/security/approvals"),

  approve: (id: string) =>
    request(`/api/v1/security/approvals/${id}/approve`, { method: "POST" }),

  deny: (id: string) =>
    request(`/api/v1/security/approvals/${id}/deny`, { method: "POST" }),

  auditLogs: () =>
    request<import("../types").AuditLog[]>("/api/v1/security/audit"),

  githubSearch: (query: string) =>
    request<import("../types").GitHubResearch>("/api/v1/github/search", {
      method: "POST",
      body: JSON.stringify({ query, limit: 10 }),
    }),

  builderAnalyze: (requestText: string) =>
    request<{ plan: import("../types").ArchitecturePlan }>("/api/v1/builder/analyze", {
      method: "POST",
      body: JSON.stringify({ request: requestText }),
    }),

  listPiHosts: () =>
    request<import("../types").PiHost[]>("/api/v1/pi/hosts"),
};
