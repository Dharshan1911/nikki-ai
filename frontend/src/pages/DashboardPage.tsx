import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { MetricCard } from "../components/MetricCard";
import type { SystemMetrics } from "../types";

export function DashboardPage() {
  const [metrics, setMetrics] = useState<SystemMetrics | null>(null);
  const [health, setHealth] = useState<string>("checking");

  useEffect(() => {
    api.health().then((h) => setHealth(h.status)).catch(() => setHealth("offline"));
    api.systemMetrics().then(setMetrics).catch(() => setMetrics(null));
  }, []);

  const modules = [
    { title: "Voice Assistant", desc: "Wake word, STT/TTS, memory", to: "/voice" },
    { title: "Linux Integration", desc: "Files, terminal, metrics", to: "/linux" },
    { title: "Raspberry Pi", desc: "SSH, deploy, sensors", to: "/pi" },
    { title: "GitHub Research", desc: "Search, compare, recommend", to: "/github" },
    { title: "Project Builder", desc: "Architecture & codegen", to: "/builder" },
    { title: "Security", desc: "Approvals & audit", to: "/approvals" },
  ];

  return (
    <div>
      <header style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "1.75rem", fontWeight: 700 }}>Dashboard</h2>
        <p style={{ color: "var(--muted)", marginTop: 8 }}>
          API status:{" "}
          <span className={health === "ok" ? "badge badge-ok" : "badge badge-danger"}>
            {health}
          </span>
        </p>
      </header>

      {metrics && (
        <div style={{ display: "flex", gap: "1rem", flexWrap: "wrap", marginBottom: "2rem" }}>
          <MetricCard label="CPU" value={metrics.cpu_percent.toFixed(1)} unit="%" />
          <MetricCard label="Memory" value={metrics.memory_percent.toFixed(1)} unit="%" />
          <MetricCard label="Disk" value={metrics.disk_percent.toFixed(1)} unit="%" />
          <MetricCard
            label="Load"
            value={metrics.load_average.map((l) => l.toFixed(2)).join(" / ")}
          />
        </div>
      )}

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))",
          gap: "1rem",
        }}
      >
        {modules.map((m) => (
          <Link key={m.to} to={m.to} className="card" style={{ display: "block" }}>
            <h3 style={{ fontSize: "1.1rem", marginBottom: 8 }}>{m.title}</h3>
            <p style={{ color: "var(--muted)", fontSize: "0.9rem" }}>{m.desc}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
