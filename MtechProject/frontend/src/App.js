import { useEffect, useState } from "react";

const defaultPayload = {
  transactionId: "TXN-1001",
  senderName: "Acme Trading LLC",
  receiverName: "Ali Reza Holdings",
  senderCountry: "US",
  receiverCountry: "IR",
  amount: 12500,
  currency: "USD",
};

const apiBaseUrl = process.env.REACT_APP_API_BASE_URL || "http://localhost:8080/api";
const analystUser = "analyst.demo";

export default function App() {
  const [payload, setPayload] = useState(defaultPayload);
  const [result, setResult] = useState(null);
  const [cases, setCases] = useState([]);
  const [selectedCaseId, setSelectedCaseId] = useState("");
  const [auditTrail, setAuditTrail] = useState([]);
  const [workflowFilter, setWorkflowFilter] = useState("ALL");
  const [queueLoading, setQueueLoading] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const loadCases = async (filterValue = workflowFilter) => {
    setQueueLoading(true);
    try {
      const query = filterValue !== "ALL" ? `?workflowStatus=${encodeURIComponent(filterValue)}` : "";
      const response = await fetch(`${apiBaseUrl}/screening/cases${query}`);
      if (!response.ok) {
        throw new Error("Failed to load analyst queue");
      }
      const data = await response.json();
      setCases(data);
    } catch (queueError) {
      setError(queueError.message);
    } finally {
      setQueueLoading(false);
    }
  };

  useEffect(() => {
    loadCases();
  }, []);

  const onChange = (event) => {
    const { name, value } = event.target;
    setPayload((current) => ({
      ...current,
      [name]: name === "amount" ? Number(value) : value,
    }));
  };

  const onSubmit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError("");

    try {
      const response = await fetch(`${apiBaseUrl}/screening`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        throw new Error("Screening request failed");
      }

      const data = await response.json();
      setResult(data);
      loadCases(workflowFilter);
    } catch (submitError) {
      setError(submitError.message);
    } finally {
      setLoading(false);
    }
  };

  const applyDecision = async (transactionId, decision) => {
    setError("");
    try {
      const response = await fetch(`${apiBaseUrl}/screening/cases/${transactionId}/decision`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          decision,
          analystUser,
          comment: "Updated via analyst dashboard",
        }),
      });

      if (!response.ok) {
        throw new Error("Unable to save decision");
      }

      loadCases(workflowFilter);
    } catch (decisionError) {
      setError(decisionError.message);
    }
  };

  const loadAuditTrail = async (transactionId) => {
    setSelectedCaseId(transactionId);
    try {
      const response = await fetch(`${apiBaseUrl}/screening/cases/${transactionId}/audit`);
      if (!response.ok) {
        throw new Error("Failed to load case audit trail");
      }
      const data = await response.json();
      setAuditTrail(data);
    } catch (auditError) {
      setError(auditError.message);
    }
  };

  const onFilterChange = (event) => {
    const nextFilter = event.target.value;
    setWorkflowFilter(nextFilter);
    loadCases(nextFilter);
  };

  return (
    <main className="app-shell">
      <section className="hero-panel">
        <p className="eyebrow">MTech Final Project</p>
        <h1>OFAC Payment Screening Workbench</h1>
        <p className="lead">
          Prototype dashboard for screening outbound payments before settlement.
        </p>
      </section>

      <section className="content-grid">
        <form className="card form-card" onSubmit={onSubmit}>
          <h2>Payment Input</h2>
          {Object.entries(payload).map(([key, value]) => (
            <label key={key} className="field">
              <span>{key}</span>
              <input name={key} value={value} onChange={onChange} />
            </label>
          ))}
          <button type="submit" disabled={loading}>
            {loading ? "Screening..." : "Run Screening"}
          </button>
          {error ? <p className="error-text">{error}</p> : null}
        </form>

        <section className="card result-card">
          <h2>Analyst Decision Panel</h2>
          {result ? (
            <>
              <div className="status-row">
                <span className={`pill ${result.status.toLowerCase()}`}>{result.status}</span>
                <strong>{result.riskScore.toFixed(1)} risk score</strong>
                <strong>{result.matchScore?.toFixed(1)}% name match</strong>
              </div>
              <p>{result.explanation}</p>
              {result.featureContributions && Object.keys(result.featureContributions).length > 0 ? (
                <>
                  <h3>Why this decision (log-odds contribution)</h3>
                  <ul>
                    {Object.entries(result.featureContributions).map(([name, value]) => (
                      <li key={name}>
                        {name}: {Number(value) >= 0 ? "+" : ""}{Number(value).toFixed(2)}
                      </li>
                    ))}
                  </ul>
                </>
              ) : null}
              <p>Model: {result.modelBackend || "N/A"} {result.modelVersion ? `(${result.modelVersion})` : ""}</p>
              <h3>Top Matched Name</h3>
              <p>{result.matchedName || "No close candidate"}</p>
              <p>Match Source: {result.matchSource || "N/A"}</p>
              <h3>Candidate Matches</h3>
              <ul>
                {result.watchlistCandidates.map((candidate) => (
                  <li key={candidate}>{candidate}</li>
                ))}
              </ul>
            </>
          ) : (
            <p>Run a screening request to view decision support output.</p>
          )}
        </section>
      </section>

      <section className="card queue-card">
        <div className="status-row">
          <h2>Analyst Queue</h2>
          <div className="queue-controls">
            <select value={workflowFilter} onChange={onFilterChange}>
              <option value="ALL">All</option>
              <option value="PENDING_REVIEW">Pending Review</option>
              <option value="AUTO_CLEARED">Auto Cleared</option>
              <option value="DECIDED">Decided</option>
            </select>
          </div>
          <button
            type="button"
            className="secondary-btn"
            onClick={() => loadCases(workflowFilter)}
            disabled={queueLoading}
          >
            {queueLoading ? "Refreshing..." : "Refresh Queue"}
          </button>
        </div>

        {cases.length === 0 ? (
          <p>No screening cases yet. Submit a payment above to populate the queue.</p>
        ) : (
          <div className="queue-list">
            {cases.map((item) => (
              <article key={item.transactionId} className="queue-item">
                <div className="status-row">
                  <strong>{item.transactionId}</strong>
                  <span className={`pill ${(item.status || "").toLowerCase()}`}>{item.status}</span>
                  <span className="pill neutral">{item.workflowStatus}</span>
                </div>
                <p>{item.explanation}</p>
                <p>
                  Risk {Number(item.riskScore).toFixed(1)} | Match {Number(item.matchScore).toFixed(1)}%
                </p>
                <p>Top Match: {item.matchedName || "None"}</p>
                <div className="action-row">
                  <button type="button" onClick={() => applyDecision(item.transactionId, "APPROVE")}>Approve</button>
                  <button type="button" onClick={() => applyDecision(item.transactionId, "ESCALATE")}>Escalate</button>
                  <button type="button" onClick={() => applyDecision(item.transactionId, "REJECT")}>Reject</button>
                  <button type="button" className="secondary-btn" onClick={() => loadAuditTrail(item.transactionId)}>
                    View Audit
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}

        {selectedCaseId ? (
          <section className="audit-panel">
            <h3>Audit Trail: {selectedCaseId}</h3>
            {auditTrail.length === 0 ? (
              <p>No audit entries found for this case.</p>
            ) : (
              <ul>
                {auditTrail.map((entry) => (
                  <li key={entry.id}>
                    {entry.createdAt} | {entry.actionType} | {entry.workflowStatus}
                    {entry.analystDecision ? ` | ${entry.analystDecision}` : ""}
                    {entry.analystUser ? ` by ${entry.analystUser}` : ""}
                    {entry.modelBackend ? ` | model: ${entry.modelBackend}` : ""}
                    {entry.rowHash ? ` | hash ${entry.rowHash.slice(0, 8)}` : ""}
                  </li>
                ))}
              </ul>
            )}
          </section>
        ) : null}
      </section>
    </main>
  );
}
