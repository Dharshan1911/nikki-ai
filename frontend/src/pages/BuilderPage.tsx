import { FormEvent, useState } from "react";
import { api } from "../api/client";
import type { ArchitecturePlan } from "../types";

export function BuilderPage() {
  const [request, setRequest] = useState("REST API for IoT sensor ingestion with PostgreSQL");
  const [plan, setPlan] = useState<ArchitecturePlan | null>(null);
  const [loading, setLoading] = useState(false);

  const analyze = async (e: FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const { plan: p } = await api.builderAnalyze(request);
      setPlan(p);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h2 style={{ marginBottom: "1rem" }}>Autonomous Project Builder</h2>
      <form onSubmit={analyze} style={{ marginBottom: "1.5rem", maxWidth: 640 }}>
        <textarea
          className="input"
          rows={3}
          value={request}
          onChange={(e) => setRequest(e.target.value)}
          style={{ marginBottom: 8 }}
        />
        <button type="submit" className="btn btn-primary" disabled={loading}>
          Analyze & Plan
        </button>
      </form>
      {plan && (
        <div className="card">
          <h3>{plan.name}</h3>
          <p style={{ color: "var(--muted)", margin: "8px 0 16px" }}>{plan.description}</p>
          <p>
            <strong>Stack:</strong> {plan.stack.join(", ")}
          </p>
          <ul style={{ marginTop: 12, paddingLeft: "1.25rem", color: "var(--muted)" }}>
            {plan.modules.map((m) => (
              <li key={m.name}>
                {m.name}: {m.role}
              </li>
            ))}
          </ul>
          <p style={{ marginTop: 12, fontSize: "0.85rem" }}>
            Generate via Chat: &quot;build project {plan.name}&quot; (requires security approval)
          </p>
        </div>
      )}
    </div>
  );
}
