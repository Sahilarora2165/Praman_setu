import { useMemo, useState } from "react";
import DiffViewer from "react-diff-viewer-continued";
import { diffLines } from "diff";
import { useRunStore } from "../store/useRunStore";

export function DiffPanel() {
  const { brokenCode, finalCode, reasoning, gateResults, accepted, loading } = useRunStore();
  const [actionMessage, setActionMessage] = useState<string | null>(null);

  const { added, removed } = useMemo(() => {
    if (!brokenCode) return { added: 0, removed: 0 };
    const parts = diffLines(brokenCode, finalCode || brokenCode);
    let addCount = 0;
    let removeCount = 0;
    for (const part of parts) {
      const lineCount = part.value ? part.value.split("\n").filter((line: string) => line.length > 0).length : 0;
      if (part.added) {
        addCount += lineCount;
      }
      if (part.removed) {
        removeCount += lineCount;
      }
    }
    return { added: addCount, removed: removeCount };
  }, [brokenCode, finalCode]);

  const handleAction = (type: string) => {
    setActionMessage(`✓ Success: Patch action '${type}' triggered successfully!`);
    setTimeout(() => setActionMessage(null), 4000);
  };

  return (
    <div className="panel">
      <div className="panel-header">
        <h2>⚡ Solution & Gates Report</h2>
        {finalCode && (
          <span className={`badge ${accepted ? "badge-success" : "badge-error"}`}>
            {accepted ? "Accepted (Pass)" : "Rejected (Fail)"}
          </span>
        )}
      </div>

      {actionMessage && (
        <div className="badge badge-success" style={{ width: "100%", padding: "0.85rem", marginBottom: "1rem", borderRadius: "10px", textTransform: "none", fontSize: "0.9rem" }}>
          {actionMessage}
        </div>
      )}

      {/* 5-Layer Safety Gates Grid */}
      {gateResults && gateResults.length > 0 && (
        <div style={{ marginBottom: "1.5rem" }}>
          <label style={{ marginBottom: "0.5rem", display: "block" }}>🛡 5-Layer Virtualized Quality Gates</label>
          <div className="gates-grid">
            {gateResults.map((gate, idx) => (
              <div key={idx} className={`gate-card ${gate.status}`}>
                <div className="gate-name">{gate.name}</div>
                <div className="gate-status">
                  {gate.status === "passed" && "🟢 PASS"}
                  {gate.status === "failed" && "🔴 FAIL"}
                  {gate.status === "skipped" && "🟡 SKIP"}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Final Code */}
      <div className="form-group">
        <label>1) Proposed Corrected Code</label>
        <pre className="meta-block">{finalCode || (loading ? "Generating patch..." : "Awaiting runner execution...")}</pre>
      </div>

      {/* Diff View */}
      <div className="form-group">
        <label>2) Code Diff Visualizer</label>
        <div style={{ margin: "0.5rem 0", fontSize: "0.85rem", color: "var(--ink-muted)" }}>
          <span style={{ color: "var(--success)" }}>+{added} lines added</span> | <span style={{ color: "var(--error)" }}>-{removed} lines removed</span>
        </div>
        <div className="diff-container">
          <DiffViewer
            oldValue={brokenCode || ""}
            newValue={finalCode || brokenCode || ""}
            splitView={false}
            useDarkTheme={true}
            styles={{
              variables: {
                dark: {
                  diffViewerBackground: "#090d16",
                  addedBackground: "rgba(16, 185, 129, 0.15)",
                  addedGutterBackground: "rgba(16, 185, 129, 0.25)",
                  removedBackground: "rgba(239, 68, 68, 0.15)",
                  removedGutterBackground: "rgba(239, 68, 68, 0.25)",
                  wordAddedBackground: "rgba(16, 185, 129, 0.3)",
                  wordRemovedBackground: "rgba(239, 68, 68, 0.3)",
                }
              }
            }}
          />
        </div>
      </div>

      {/* Reasoning */}
      <div className="form-group">
        <label>3) Explainability (Agent Reasoning)</label>
        <div className="meta-block" style={{ fontStyle: "normal", color: "#e5e7eb" }}>
          {reasoning || (loading ? "Generating reasoning..." : "Awaiting runner explanation...")}
        </div>
      </div>

      {/* Action Buttons */}
      {finalCode && (
        <div className="action-row">
          <button className="btn" onClick={() => handleAction("apply")}>
            Apply Patch
          </button>
          <button className="btn btn-secondary" onClick={() => handleAction("pr")}>
            Create PR
          </button>
          <button className="btn btn-secondary" style={{ color: "var(--error)" }} onClick={() => handleAction("reject")}>
            Reject
          </button>
        </div>
      )}
    </div>
  );
}
