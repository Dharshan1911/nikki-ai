import { usePolling } from "../hooks/usePolling";
import { api } from "../api/client";
import type { Approval } from "../types";

export function ApprovalsPage() {
  const { data, error, loading } = usePolling(() => api.listApprovals(), 4000);

  const handle = async (id: string, action: "approve" | "deny") => {
    if (action === "approve") await api.approve(id);
    else await api.deny(id);
    window.location.reload();
  };

  const items = data ?? [];

  return (
    <div>
      <h2 style={{ marginBottom: "1rem" }}>Security Approvals</h2>
      {loading && <p style={{ color: "var(--muted)" }}>Loading...</p>}
      {error && <p className="badge badge-danger">{error}</p>}
      {items.length === 0 && !loading && (
        <div className="card">
          <p style={{ color: "var(--muted)" }}>No pending approvals.</p>
        </div>
      )}
      {items.map((a: Approval) => (
        <div key={a.id} className="card" style={{ marginBottom: 12 }}>
          <div style={{ display: "flex", gap: 8, marginBottom: 8 }}>
            <span className={`badge ${a.risk_level === "CRITICAL" ? "badge-danger" : "badge-warn"}`}>
              {a.risk_level}
            </span>
            <span className="badge badge-ok">{a.action_type}</span>
          </div>
          <p>{a.summary}</p>
          <div style={{ marginTop: 12, display: "flex", gap: 8 }}>
            <button className="btn btn-primary" onClick={() => handle(a.id, "approve")}>
              Approve
            </button>
            <button className="btn btn-ghost" onClick={() => handle(a.id, "deny")}>
              Deny
            </button>
          </div>
        </div>
      ))}
    </div>
  );
}
