import { useEffect, useState } from "react";
import api from "../services/api";

type Backup = {
  filename: string;
  size_bytes: number;
};

export default function Backups() {
  const [backups, setBackups] = useState<Backup[]>([]);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [working, setWorking] = useState(false);

  async function loadBackups() {
    try {
      const response = await api.get("/backups");
      setBackups(response.data);
    } catch {
      setError("Unable to load backups.");
    }
  }

  useEffect(() => {
    loadBackups();
  }, []);

  async function createBackup() {
    setWorking(true);
    setError("");
    setMessage("");

    try {
      const response = await api.post("/backups/create");
      setMessage(response.data.message);
      await loadBackups();
    } catch (requestError: any) {
      setError(
        requestError?.response?.data?.detail ||
          requestError?.message ||
          "Backup creation failed."
      );
    } finally {
      setWorking(false);
    }
  }

  async function download(filename: string) {
    const response = await api.get(`/backups/${filename}/download`, {
      responseType: "blob",
    });

    const url = URL.createObjectURL(response.data);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    link.click();
    URL.revokeObjectURL(url);
  }

  async function restore(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    setWorking(true);
    setError("");
    setMessage("");

    try {
      const response = await api.post("/backups/restore", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      setMessage(response.data.message);
    } catch (requestError: any) {
      setError(
        requestError?.response?.data?.detail ||
          requestError?.message ||
          "Restore failed."
      );
    } finally {
      setWorking(false);
    }
  }

  return (
    <>
      <header className="page-header">
        <div>
          <div className="eyebrow">Operations</div>
          <h1>Backups</h1>
          <p className="page-description">
            Create, download and restore PostgreSQL database backups.
          </p>
        </div>
      </header>

      <section className="card" style={{ marginBottom: 24 }}>
        <button type="button" onClick={createBackup} disabled={working}>
          {working ? "Working..." : "Create backup"}
        </button>

        <div style={{ marginTop: 20 }}>
          <label>Restore from SQL backup</label>
          <input type="file" accept=".sql" onChange={restore} />
        </div>

        {error && <p style={{ color: "#b91c1c" }}>{error}</p>}
        {message && <p style={{ color: "#15803d" }}>{message}</p>}
      </section>

      <section className="card">
        <h2>Available backups</h2>

        <table className="table">
          <thead>
            <tr>
              <th>Backup</th>
              <th>Size</th>
              <th>Download</th>
            </tr>
          </thead>
          <tbody>
            {backups.map((backup) => (
              <tr key={backup.filename}>
                <td>{backup.filename}</td>
                <td>{Math.round(backup.size_bytes / 1024)} KB</td>
                <td>
                  <button
                    type="button"
                    className="button-secondary"
                    onClick={() => download(backup.filename)}
                  >
                    Download
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  );
}
