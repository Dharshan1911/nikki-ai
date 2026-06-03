import { usePolling } from "../hooks/usePolling";
import { api } from "../api/client";
import type { AuditLog } from "../types";

export function AuditPage() {
  const { data, error } = usePolling(() => api.auditLogs(), 5000);
  const logs = data ?? [];

  return (
    <div>
      <h2 style={{ marginBottom: "1rem" }}>Audit Log</h2>
      {error && <p className="badge badge-danger">{error}</p>}
      <div className="card" style={{ padding: 0, overflow: "hidden" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.85rem" }}>
          <thead>
            <tr style={{ background: "var(--surface-2)", textAlign: "left" }}>
              <th style={{ padding: "0.75rem 1rem" }}>Time</th>
              <th style={{ padding: "0.75rem 1rem" }}>Action</th>
              <th style={{ padding: "0.75rem 1rem" }}>Outcome</th>
              <th style={{ padding: "0.75rem 1rem" }}>Resource</th>
            </tr>
          </thead>
          <tbody>
            {logs.map((log: AuditLog) => (
              <tr key={log.id} style={{ borderTop: "1px solid var(--border)" }}>
                <td style={{ padding: "0.65rem 1rem", fontFamily: "var(--mono)", fontSize: "0.75rem" }}>
                  {new Date(log.created_at).toLocaleString()}
                </td>
                <td style={{ padding: "0.65rem 1rem" }}>{log.action_type}</td>
                <td style={{ padding: "0.65rem 1rem" }}>
                  <span
                    className={`badge ${
                      log.outcome === "success" || log.outcome === "approved"
                        ? "badge-ok"
                        : log.outcome === "denied"
                          ? "badge-danger"
                          : "badge-warn"
                    }`}
                  >
                    {log.outcome}
                  </span>
                </td>
                <td style={{ padding: "0.65rem 1rem", color: "var(--muted)" }}>
                  {log.resource?.slice(0, 60) ?? "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {logs.length === 0 && (
          <p style={{ padding: "1.5rem", color: "var(--muted)" }}>No audit entries yet.</p>
        )}
      </div>
    </div>
  );
}
