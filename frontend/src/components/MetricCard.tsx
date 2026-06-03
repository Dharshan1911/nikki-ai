interface Props {
  label: string;
  value: string;
  unit?: string;
}

export function MetricCard({ label, value, unit }: Props) {
  return (
    <div className="card" style={{ minWidth: 140 }}>
      <div style={{ fontSize: "0.8rem", color: "var(--muted)", marginBottom: 8 }}>{label}</div>
      <div style={{ fontSize: "1.75rem", fontWeight: 700, fontFamily: "var(--mono)" }}>
        {value}
        {unit && (
          <span style={{ fontSize: "0.9rem", color: "var(--muted)", marginLeft: 4 }}>{unit}</span>
        )}
      </div>
    </div>
  );
}
