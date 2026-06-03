export function VoicePage() {
  return (
    <div>
      <h2 style={{ marginBottom: "1rem" }}>Voice Assistant</h2>
      <div className="card" style={{ marginBottom: "1rem" }}>
        <h3 style={{ marginBottom: 8 }}>Wake word</h3>
        <p style={{ color: "var(--muted)", fontSize: "0.9rem" }}>
          Default wake word: <code style={{ fontFamily: "var(--mono)" }}>nexus</code>. Configure via{" "}
          <code>WAKE_WORD</code> in environment.
        </p>
      </div>
      <div className="card">
        <h3 style={{ marginBottom: 8 }}>Pipeline</h3>
        <ul style={{ color: "var(--muted)", paddingLeft: "1.25rem", lineHeight: 1.8 }}>
          <li>POST /api/v1/voice/transcribe — upload audio for STT</li>
          <li>POST /api/v1/voice/synthesize — text to speech</li>
          <li>WS /api/v1/voice/stream — continuous session</li>
          <li>Conversation memory shared with Chat orchestrator</li>
        </ul>
        <p style={{ marginTop: 16, fontSize: "0.85rem", color: "var(--muted)" }}>
          Plug in Whisper (local) and Piper for fully offline voice on Linux.
        </p>
      </div>
    </div>
  );
}
