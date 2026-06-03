import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { PiHost } from "../types";

export function PiPage() {
  const [hosts, setHosts] = useState<PiHost[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listPiHosts().then(setHosts).catch((e) => setError(e.message));
  }, []);

  return (
    <div>
      <h2 style={{ marginBottom: "1rem" }}>Raspberry Pi</h2>
      {error && <p className="badge badge-warn">{error}</p>}
      {hosts.length === 0 ? (
        <div className="card">
          <p style={{ color: "var(--muted)" }}>
            No Pi hosts registered. Add via POST /api/v1/pi/hosts with name, host, and SSH credentials.
          </p>
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {hosts.map((h) => (
            <div key={h.id} className="card">
              <strong>{h.name}</strong>
              <p style={{ color: "var(--muted)", fontFamily: "var(--mono)", fontSize: "0.85rem" }}>
                {h.username}@{h.host}:{h.port}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
