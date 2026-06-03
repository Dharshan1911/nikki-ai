import { FormEvent, useState } from "react";
import { api } from "../api/client";
import type { AgentRunResponse } from "../types";

interface Message {
  role: "user" | "assistant";
  content: string;
  agent?: string;
}

export function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [conversationId] = useState<string | undefined>();

  const send = async (e: FormEvent) => {
    e.preventDefault();
    if (!input.trim() || loading) return;
    const text = input.trim();
    setInput("");
    setMessages((m) => [...m, { role: "user", content: text }]);
    setLoading(true);
    try {
      const res: AgentRunResponse = await api.runAgent(text, conversationId);
      setMessages((m) => [
        ...m,
        {
          role: "assistant",
          content: res.message || `Task ${res.status} (${res.agent_name})`,
          agent: res.agent_name,
        },
      ]);
      if (res.approval_id) {
        setMessages((m) => [
          ...m,
          {
            role: "assistant",
            content: `Approval required. Review in Security → Approvals (ID: ${res.approval_id})`,
          },
        ]);
      }
    } catch (err) {
      setMessages((m) => [
        ...m,
        { role: "assistant", content: err instanceof Error ? err.message : "Request failed" },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: 800, display: "flex", flexDirection: "column", height: "calc(100vh - 4rem)" }}>
      <h2 style={{ marginBottom: "1rem" }}>Orchestrator Chat</h2>
      <div
        className="card"
        style={{ flex: 1, overflow: "auto", marginBottom: "1rem", display: "flex", flexDirection: "column", gap: 12 }}
      >
        {messages.length === 0 && (
          <p style={{ color: "var(--muted)" }}>
            Ask Nexus to manage Linux, research GitHub repos, build projects, or control your Pi.
          </p>
        )}
        {messages.map((msg, i) => (
          <div
            key={i}
            style={{
              alignSelf: msg.role === "user" ? "flex-end" : "flex-start",
              maxWidth: "85%",
              padding: "0.75rem 1rem",
              borderRadius: 10,
              background: msg.role === "user" ? "var(--accent-dim)" : "var(--surface-2)",
              color: msg.role === "user" ? "#041410" : "var(--text)",
            }}
          >
            {msg.agent && (
              <span className="badge badge-ok" style={{ marginBottom: 6, display: "block" }}>
                {msg.agent}
              </span>
            )}
            {msg.content}
          </div>
        ))}
      </div>
      <form onSubmit={send} style={{ display: "flex", gap: 8 }}>
        <input
          className="input"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Message Nexus AI..."
          disabled={loading}
        />
        <button type="submit" className="btn btn-primary" disabled={loading}>
          {loading ? "..." : "Send"}
        </button>
      </form>
    </div>
  );
}
