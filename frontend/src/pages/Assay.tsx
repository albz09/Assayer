import { FormEvent, useState } from "react";
import api from "../services/api";

type AssayReport = {
  assay_id: string;
  risk_level: string;
  similarity_percent: number;
  difference_percent: number;
  omitted_clauses: { type?: string; reference_text: string }[];
  altered_figures: {
    type?: string;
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

  async function downloadReport() {
    if (!report) return;

    const [{ jsPDF }, { default: autoTable }] = await Promise.all([
      import("jspdf"),
      import("jspdf-autotable"),
    ]);

    const doc = new jsPDF({ unit: "pt", format: "a4" });
    const margin = 40;
    const pageWidth = doc.internal.pageSize.getWidth();
    const pageHeight = doc.internal.pageSize.getHeight();
    const generated = new Date().toLocaleString("en-AU", {
      dateStyle: "long",
      timeStyle: "short",
    });

    doc.setFont("helvetica", "bold");
    doc.setFontSize(18);
    doc.text("Assayer Delta Report", margin, 55);

    doc.setFont("helvetica", "normal");
    doc.setFontSize(10);
    doc.setTextColor(90);
    doc.text(`Assay ID: ${report.assay_id}`, margin, 75);
    doc.text(`Generated: ${generated}`, margin, 90);
    doc.setTextColor(0);

    doc.setFont("helvetica", "bold");
    doc.setFontSize(14);
    doc.text(`Risk level: ${report.risk_level.toUpperCase()}`, margin, 120);

    autoTable(doc, {
      startY: 135,
      head: [["Similarity", "Difference", "Omissions", "Figure changes"]],
      body: [[
        `${report.similarity_percent}%`,
        `${report.difference_percent}%`,
        String(report.summary.omissions),
        String(report.summary.figure_changes),
      ]],
      theme: "grid",
      headStyles: { fillColor: [30, 41, 59] },
      margin: { left: margin, right: margin },
    });

    const afterSummary = (doc as any).lastAutoTable.finalY + 25;
    doc.setFont("helvetica", "bold");
    doc.setFontSize(12);
    doc.text("Omitted or altered clauses", margin, afterSummary);

    if (
      report.omitted_clauses.length === 0 &&
      report.altered_figures.length === 0
    ) {
      doc.setFont("helvetica", "normal");
      doc.setFontSize(10);
      doc.text(
        "No material omissions or figure changes detected.",
        margin,
        afterSummary + 18
      );
    } else {
      const rows = [
        ...report.omitted_clauses.map((f) => [
          f.type || "omission",
          f.reference_text,
          "Not found",
        ]),
        ...report.altered_figures.map((f) => [
          f.type || "figure change",
          f.reference_text,
          f.target_text || "Not found",
        ]),
      ];

      autoTable(doc, {
        startY: afterSummary + 10,
        head: [["Finding", "Reference Standard", "Target Payload"]],
        body: rows,
        theme: "grid",
        styles: { fontSize: 9, cellPadding: 5, overflow: "linebreak" },
        headStyles: { fillColor: [30, 41, 59] },
        columnStyles: {
          0: { cellWidth: 80 },
          1: { cellWidth: "auto" },
          2: { cellWidth: "auto" },
        },
        margin: { left: margin, right: margin },
      });
    }

    const pages = doc.getNumberOfPages();
    for (let i = 1; i <= pages; i++) {
      doc.setPage(i);
      doc.setFont("helvetica", "normal");
      doc.setFontSize(8);
      doc.setTextColor(120);
      doc.text(
        "Generated on demand in your browser. Documents and results are not stored on the server.",
        margin,
        pageHeight - 25
      );
      doc.text(`Page ${i} of ${pages}`, pageWidth - margin, pageHeight - 25, {
        align: "right",
      });
    }

    doc.save(`assayer-delta-report-${report.assay_id}.pdf`);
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
              Download PDF report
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
