import { NavLink, Outlet } from "react-router-dom";

const nav = [
  { to: "/", label: "Dashboard" },
  { to: "/chat", label: "Chat" },
  { to: "/voice", label: "Voice" },
  { to: "/linux", label: "Linux" },
  { to: "/pi", label: "Raspberry Pi" },
  { to: "/github", label: "GitHub" },
  { to: "/builder", label: "Builder" },
  { to: "/approvals", label: "Approvals" },
  { to: "/audit", label: "Audit" },
];

export function Layout() {
  return (
    <div style={{ display: "flex", minHeight: "100vh" }}>
      <aside
        style={{
          width: 220,
          borderRight: "1px solid var(--border)",
          padding: "1.5rem 0",
          background: "var(--surface)",
        }}
      >
        <div style={{ padding: "0 1.25rem 1.5rem" }}>
          <h1 style={{ fontSize: "1.25rem", fontWeight: 700 }}>
            Nexus <span style={{ color: "var(--accent)" }}>AI</span>
          </h1>
          <p style={{ fontSize: "0.75rem", color: "var(--muted)", marginTop: 4 }}>
            Local-first engineering assistant
          </p>
        </div>
        <nav>
          {nav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              style={({ isActive }) => ({
                display: "block",
                padding: "0.55rem 1.25rem",
                fontSize: "0.9rem",
                color: isActive ? "var(--accent)" : "var(--muted)",
                borderLeft: isActive ? "3px solid var(--accent)" : "3px solid transparent",
                background: isActive ? "rgba(0,212,170,0.06)" : "transparent",
              })}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main style={{ flex: 1, padding: "1.75rem 2rem", overflow: "auto" }}>
        <Outlet />
      </main>
    </div>
  );
}
