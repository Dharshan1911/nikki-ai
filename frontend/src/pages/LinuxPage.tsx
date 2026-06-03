import { usePolling } from "../hooks/usePolling";
import { api } from "../api/client";
import { MetricCard } from "../components/MetricCard";

export function LinuxPage() {
  const { data: metrics, error } = usePolling(() => api.systemMetrics(), 3000);

  return (
    <div>
      <h2 style={{ marginBottom: "1rem" }}>Linux Integration</h2>
      {error && <p className="badge badge-danger">{error}</p>}
      {metrics && (
        <div style={{ display: "flex", gap: "1rem", flexWrap: "wrap", marginBottom: "2rem" }}>
          <MetricCard label="CPU" value={metrics.cpu_percent.toFixed(1)} unit="%" />
          <MetricCard label="RAM" value={metrics.memory_percent.toFixed(1)} unit="%" />
          <MetricCard
            label="Available"
            value={metrics.memory_available_mb.toFixed(0)}
            unit="MB"
          />
          <MetricCard label="Disk" value={metrics.disk_percent.toFixed(1)} unit="%" />
        </div>
      )}
      <div className="card">
        <h3 style={{ marginBottom: 12 }}>Capabilities</h3>
        <ul style={{ color: "var(--muted)", lineHeight: 1.9, paddingLeft: "1.25rem" }}>
          <li>File list / read / write (writes require approval when risky)</li>
          <li>Application launch</li>
          <li>Terminal execution with command risk assessment</li>
          <li>Real-time system metrics (this page)</li>
        </ul>
      </div>
    </div>
  );
}
