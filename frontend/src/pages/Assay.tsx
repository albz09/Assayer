import { FormEvent, useState } from "react";
import api from "../services/api";

type AssayReport = {
  assay_id: string;
  risk_level: string;
  similarity_percent: number;
  difference_percent: number;
  omitted_clauses: { reference_text: string }[];
  altered_figures: {
    reference_text: string;
    target_text: string;
    reference_values: string[];
    target_values: string[];
  }[];
  summary: {
    omissions: number;
    figure_changes: number;
  };
};

export default function Assay() {
  const [reference, setReference] = useState<File | null>(null);
  const [target, setTarget] = useState<File | null>(null);
  const [report, setReport] = useState<AssayReport | null>(null);
  const [error, setError] = useState("");
  const [working, setWorking] = useState(false);

  async function runAssay(event: FormEvent) {
    event.preventDefault();
    setError("");
    setReport(null);

    if (!reference || !target) {
      setError("Upload both a reference standard and a target document.");
      return;
    }

    const formData = new FormData();
    formData.append("reference", reference);
    formData.append("target", target);

    setWorking(true);

    try {
      const response = await api.post("/assay/compare", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setReport(response.data);
    } catch (requestError: any) {
      setError(
        requestError?.response?.data?.detail || "Assay could not be completed."
      );
    } finally {
      setWorking(false);
    }
  }

  function downloadReport() {
    if (!report) return;

    const blob = new Blob([JSON.stringify(report, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `assayer-delta-report-${report.assay_id}.json`;
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <>
      <header className="page-header">
        <div>
          <div className="eyebrow">Differential Document Search</div>
          <h1>Assay Engine</h1>
          <p className="page-description">
            Compare a vetted Reference Standard against a Target Payload to
            isolate omitted clauses, structural discrepancies and altered
            figures.
          </p>
        </div>
      </header>

      <section className="card" style={{ marginBottom: 24 }}>
        <form onSubmit={runAssay}>
          <div className="grid">
            <div>
              <label>Reference Standard</label>
              <input
                type="file"
                accept=".pdf,.txt,.md"
                onChange={(event) =>
                  setReference(event.target.files?.[0] || null)
                }
                required
              />
            </div>

            <div>
              <label>Target Payload</label>
              <input
                type="file"
                accept=".pdf,.txt,.md"
                onChange={(event) => setTarget(event.target.files?.[0] || null)}
                required
              />
            </div>

            <div>
              <label>Run Assay</label>
              <button type="submit" disabled={working}>
                {working ? "Analysing..." : "Run Assay"}
              </button>
            </div>
          </div>
        </form>

        {error && <p style={{ color: "#b91c1c" }}>{error}</p>}
      </section>

      {report && (
        <section className="card">
          <div className="page-header">
            <div>
              <div className="eyebrow">Delta Report</div>
              <h1>{report.risk_level} risk</h1>
            </div>

            <button
              type="button"
              className="button-secondary"
              onClick={downloadReport}
            >
              Download report
            </button>
          </div>

          <div className="grid">
            <div className="card">
              <div className="stat-label">Similarity</div>
              <div className="stat-value">
                {report.similarity_percent}%
              </div>
            </div>

            <div className="card">
              <div className="stat-label">Omissions</div>
              <div className="stat-value">
                {report.summary.omissions}
              </div>
            </div>

            <div className="card">
              <div className="stat-label">Figure changes</div>
              <div className="stat-value">
                {report.summary.figure_changes}
              </div>
            </div>
          </div>

          <h3>Omitted or altered clauses</h3>

          {report.omitted_clauses.length === 0 &&
          report.altered_figures.length === 0 ? (
            <p>No material omissions or figure changes detected.</p>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>Finding</th>
                  <th>Reference Standard</th>
                  <th>Target Payload</th>
                </tr>
              </thead>
              <tbody>
                {report.omitted_clauses.map((finding, index) => (
                  <tr key={`omission-${index}`}>
                    <td>
                      <span className="badge badge-inactive">
                        {finding.type}
                      </span>
                    </td>
                    <td>{finding.reference_text}</td>
                    <td>Not found</td>
                  </tr>
                ))}

                {report.altered_figures.map((finding, index) => (
                  <tr key={`figure-${index}`}>
                    <td>
                      <span className="badge badge-admin">
                        {finding.type}
                      </span>
                    </td>
                    <td>{finding.reference_text}</td>
                    <td>{finding.target_text || "Not found"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      )}
    </>
  );
}
