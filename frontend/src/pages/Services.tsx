import { useEffect, useState } from "react";
import api from "../services/api";

type Item = {
  name: string;
  role: string;
  status: "ok" | "warn" | "down";
  detail: string;
  ms: number | null;
};

const colours = { ok: "#1a7f4b", warn: "#b7791f", down: "#c53030" };
const labels = { ok: "Running", warn: "Attention", down: "Down" };

export default function Services() {
  const [items, setItems] = useState<Item[]>([]);
  const [checked, setChecked] = useState("");
  const [error, setError] = useState("");

  async function load() {
    try {
      const response = await api.get("/admin/services");
      setItems(response.data.services);
      setChecked(new Date(response.data.checked_at).toLocaleTimeString());
      setError("");
    } catch {
      setError("Could not load service status.");
    }
  }

  useEffect(() => {
    load();
    const timer = setInterval(load, 30000);
    return () => clearInterval(timer);
  }, []);

  return (
    <div>
      <h1>Services</h1>
      <p>
        Live health of the platform components. Refreshes every 30 seconds
        {checked ? ` (last checked ${checked})` : ""}.
      </p>
      {error && <p style={{ color: colours.down }}>{error}</p>}
      <table style={{ width: "100%", borderCollapse: "collapse" }}>
        <thead>
          <tr style={{ textAlign: "left" }}>
            <th>Service</th>
            <th>Role</th>
            <th>Status</th>
            <th>Detail</th>
            <th>Response</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <tr key={item.name}>
              <td>{item.name}</td>
              <td>{item.role}</td>
              <td>
                <span style={{ color: colours[item.status], fontWeight: 600 }}>
                  {"\u25CF "}
                  {labels[item.status]}
                </span>
              </td>
              <td>{item.detail}</td>
              <td>{item.ms === null ? "-" : `${item.ms} ms`}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <button type="button" onClick={load} style={{ marginTop: 16 }}>
        Refresh now
      </button>
    </div>
  );
}
