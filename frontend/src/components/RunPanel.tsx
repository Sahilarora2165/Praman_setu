import { useRunStore } from "../store/useRunStore";

export function RunPanel() {
  const {
    filename,
    brokenCode,
    errorMessage,
    testCode,
    setFilename,
    setBrokenCode,
    setErrorMessage,
    setTestCode,
    runPipeline,
    loading,
    error,
    events,
  } = useRunStore();

  const onFileChange = (file: File | null) => {
    if (!file) {
      return;
    }
    setFilename(file.name);
    const reader = new FileReader();
    reader.onload = () => {
      setBrokenCode(String(reader.result ?? ""));
    };
    reader.readAsText(file);
  };

  return (
    <div className="panel">
      <div className="panel-header">
        <h2>📥 Intake Config</h2>
        <span className="badge badge-info">Python</span>
      </div>

      <div className="form-group">
        <label>Filename</label>
        <input 
          type="text" 
          value={filename} 
          onChange={(e) => setFilename(e.target.value)} 
          placeholder="target.py"
        />
      </div>

      <div className="form-group">
        <label>Upload File</label>
        <div className="file-upload-wrapper">
          <div className="file-upload-btn">Choose file...</div>
          <input
            type="file"
            accept=".py,text/x-python,text/plain"
            onChange={(e) => onFileChange(e.target.files?.[0] ?? null)}
          />
          <span className="file-name-display">{filename || "No file uploaded"}</span>
        </div>
      </div>

      <div className="form-group">
        <label>Broken Python Code</label>
        <textarea
          value={brokenCode}
          onChange={(e) => setBrokenCode(e.target.value)}
          rows={8}
          placeholder="def function(): ..."
        />
      </div>

      <div className="form-group">
        <label>Runtime Error / Traceback</label>
        <textarea
          value={errorMessage}
          onChange={(e) => setErrorMessage(e.target.value)}
          rows={3}
          placeholder="ZeroDivisionError: division by zero"
        />
      </div>

      <div className="form-group">
        <label>Validation Test Code (pytest)</label>
        <textarea
          value={testCode}
          onChange={(e) => setTestCode(e.target.value)}
          rows={5}
          placeholder="def test_function(): ..."
        />
      </div>

      <button className="btn" onClick={() => runPipeline()} disabled={loading}>
        {loading ? (
          <>
            <span className="status-indicator"></span> Orchestrating Agents...
          </>
        ) : (
          "🚀 Run PatchMind Pipeline"
        )}
      </button>

      {error ? <div className="warn">{error}</div> : null}

      {/* Agent Timeline Section */}
      {(events.length > 0 || loading) && (
        <div style={{ marginTop: "2rem" }}>
          <div className="panel-header" style={{ marginBottom: "1rem" }}>
            <h2>⛓ Agent Timeline (LangGraph)</h2>
          </div>
          <ul className="timeline">
            {events.map((evt, idx) => (
              <li key={idx} className="timeline-item">
                <div className="timeline-dot completed"></div>
                <div className="timeline-header">
                  <span className="timeline-role badge badge-info">{evt.role}</span>
                  <span className="timeline-summary">{evt.summary}</span>
                </div>
                <pre className="timeline-body">{evt.output}</pre>
              </li>
            ))}
            {loading && (
              <li className="timeline-item">
                <div className="timeline-dot active"></div>
                <div className="timeline-header">
                  <span className="timeline-role" style={{ color: "var(--accent)" }}>Orchestrating...</span>
                  <span className="timeline-summary">Processing next node</span>
                </div>
              </li>
            )}
          </ul>
        </div>
      )}
    </div>
  );
}
