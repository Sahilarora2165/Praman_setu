import { DiffPanel } from "../components/DiffPanel";
import { RunPanel } from "../components/RunPanel";

export function Dashboard() {
  return (
    <main className="app-shell">
      <header>
        <div className="logo-group">
          <h1>
            <span>✦</span> PatchMind
          </h1>
          <p>Multi-agent code bug-fixing and security hardening pipeline</p>
        </div>
        <div className="system-status">
          <span className="status-indicator"></span>
          <span>Orchestrator: Online</span>
        </div>
      </header>

      <section className="grid">
        <RunPanel />
        <DiffPanel />
      </section>
    </main>
  );
}
