import { useEffect, useState } from "react";
import api from "../services/api";

type Stats = {
  documents_today: number;
  high_risk_today: number;
  reports_total: number;
};

export default function Dashboard() {
  const [stats, setStats] = useState<Stats | null>(null);

  useEffect(() => {
    api
      .get("/admin/dashboard")
      .then((response) => setStats(response.data))
      .catch(() => setStats(null));
  }, []);

  return (
    <>
      <header className="page-header">
        <div>
          <div className="eyebrow">Overview</div>
          <h1>Command Centre</h1>
          <p className="page-description">
            Monitor platform availability, document processing activity and
            risk outcomes.
          </p>
        </div>

      </header>

      <section className="grid">
        <div className="card">
          <div className="stat-label">Documents today</div>
          <div className="stat-value">
            {stats ? stats.documents_today : "–"}
          </div>
        </div>

        <div className="card">
          <div className="stat-label">High-risk findings</div>
          <div className="stat-value">
            {stats ? stats.high_risk_today : "–"}
          </div>
        </div>

        <div className="card">
          <div className="stat-label">Reports generated</div>
          <div className="stat-value">
            {stats ? stats.reports_total : "–"}
          </div>
        </div>
      </section>

    </>
  );
}
