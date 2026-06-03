import { FormEvent, useState } from "react";
import { api } from "../api/client";
import type { GitHubResearch } from "../types";

export function GitHubPage() {
  const [query, setQuery] = useState("fastapi authentication");
  const [result, setResult] = useState<GitHubResearch | null>(null);
  const [loading, setLoading] = useState(false);

  const search = async (e: FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const data = await api.githubSearch(query);
      setResult(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h2 style={{ marginBottom: "1rem" }}>GitHub Research Agent</h2>
      <form onSubmit={search} style={{ display: "flex", gap: 8, marginBottom: "1.5rem", maxWidth: 560 }}>
        <input className="input" value={query} onChange={(e) => setQuery(e.target.value)} />
        <button type="submit" className="btn btn-primary" disabled={loading}>
          Search
        </button>
      </form>
      {result?.best_repository && (
        <div className="card" style={{ marginBottom: "1rem", borderColor: "var(--accent)" }}>
          <span className="badge badge-ok">Recommended</span>
          <h3 style={{ marginTop: 8 }}>{result.best_repository.full_name}</h3>
          <p style={{ color: "var(--muted)", marginTop: 4 }}>
            Score: {result.best_repository.maintenance_score} —{" "}
            {result.best_repository.recommendation_reason}
          </p>
        </div>
      )}
      {result && (
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {result.repositories.map((r) => (
            <div key={r.full_name} className="card" style={{ padding: "1rem" }}>
              <div style={{ display: "flex", justifyContent: "space-between" }}>
                <strong>{r.full_name}</strong>
                <span className="badge badge-ok">{r.maintenance_score}</span>
              </div>
              <p style={{ fontSize: "0.85rem", color: "var(--muted)", marginTop: 4 }}>
                ★ {r.stars} · forks {r.forks}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
