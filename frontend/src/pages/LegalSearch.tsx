import { FormEvent, useState } from "react";
import api from "../services/api";

type LegislationResult = {
  title: string;
  type: string;
  status: string;
  url: string;
};

export default function LegalSearch() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<LegislationResult[]>([]);
  const [totalResults, setTotalResults] = useState(0);
  const [austliiUrl, setAustliiUrl] = useState("");
  const [error, setError] = useState("");
  const [searched, setSearched] = useState(false);
  const [loading, setLoading] = useState(false);

  async function search(event: FormEvent) {
    event.preventDefault();
    setError("");
    setResults([]);
    setAustliiUrl("");
    setLoading(true);
    setSearched(true);

    try {
      const legislation = await api.get("/search/legislation/results", {
        params: { q: query },
      });

      setResults(legislation.data.results || []);
      setTotalResults(legislation.data.total_results || 0);

      const austlii = await api.get("/search/austlii", {
        params: { q: query },
      });

      setAustliiUrl(austlii.data.search_url);
    } catch (requestError: any) {
      setError(
        requestError?.response?.data?.detail ||
          "Legislation search failed."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <header className="page-header">
        <div>
          <div className="eyebrow">Research</div>
          <h1>Legal Search</h1>
          <p className="page-description">
            Search Commonwealth legislation and AustLII from one secure
            interface.
          </p>
        </div>
      </header>

      <section className="card" style={{ marginBottom: 24 }}>
        <form onSubmit={search}>
          <label>Search Commonwealth legislation</label>
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="e.g. Privacy Act 1988"
            required
          />

          <button type="submit" disabled={loading}>
            {loading ? "Searching..." : "Search legislation"}
          </button>
        </form>

        {error && <p style={{ color: "#b91c1c" }}>{error}</p>}
      </section>

      {searched && (
        <section className="card">
          <div className="page-header">
            <div>
              <div className="eyebrow">Federal Register of Legislation</div>
              <h1>Results</h1>
              <p className="page-description">
                {totalResults} matching Commonwealth records for “{query}”.
              </p>
            </div>
          </div>

          {results.length === 0 ? (
            <p>No results found.</p>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>Title</th>
                  <th>Type</th>
                  <th>Status</th>
                  <th>Open</th>
                </tr>
              </thead>
              <tbody>
                {results.map((result, index) => (
                  <tr key={`${result.url}-${index}`}>
                    <td>{result.title}</td>
                    <td>{result.type}</td>
                    <td>{result.status || "—"}</td>
                    <td>
                      <a
                        href={result.url}
                        target="_blank"
                        rel="noreferrer"
                      >
                        View
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      )}

      {austliiUrl && (
        <section className="card" style={{ marginTop: 24 }}>
          <h2>AustLII</h2>
          <p>
            AustLII results open in a new tab because AustLII does not provide
            a stable public JSON search API for direct in-app embedding.
          </p>

          <a href={austliiUrl} target="_blank" rel="noreferrer">
            Open AustLII results for “{query}”
          </a>
        </section>
      )}
    </>
  );
}
