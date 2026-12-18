export default function Dashboard() {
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

        <span className="status-pill">● All systems operational</span>
      </header>

      <section className="grid">
        <div className="card">
          <div className="stat-label">Documents today</div>
          <div className="stat-value">0</div>
        </div>

        <div className="card">
          <div className="stat-label">High-risk findings</div>
          <div className="stat-value">0</div>
        </div>

        <div className="card">
          <div className="stat-label">Reports generated</div>
          <div className="stat-value">0</div>
        </div>
      </section>

      <section className="card">
        <h2>Platform status</h2>
        <table className="table">
          <tbody>
            <tr>
              <td>API service</td>
              <td>
                <span className="badge badge-active">Online</span>
              </td>
            </tr>
            <tr>
              <td>PostgreSQL</td>
              <td>
                <span className="badge badge-active">Connected</span>
              </td>
            </tr>
            <tr>
              <td>Celery worker</td>
              <td>
                <span className="badge badge-active">Running</span>
              </td>
            </tr>
          </tbody>
        </table>
      </section>
    </>
  );
}
