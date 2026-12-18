import { FormEvent, useEffect, useState } from "react";
import api from "../services/api";

type LibraryDocument = {
  id: number;
  title: string;
  filename: string;
  category: string;
  uploaded_by: string;
  created_at: string;
};

export default function Library() {
  const [documents, setDocuments] = useState<LibraryDocument[]>([]);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("General");
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [working, setWorking] = useState(false);

  async function loadDocuments() {
    try {
      const response = await api.get("/library/documents");
      setDocuments(response.data);
    } catch {
      setError("Unable to load Legal Library.");
    }
  }

  useEffect(() => {
    loadDocuments();
  }, []);

  async function upload(event: FormEvent) {
    event.preventDefault();
    setError("");
    setMessage("");

    if (!file) {
      setError("Choose a document to upload.");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);
    formData.append("title", title);
    formData.append("category", category);

    setWorking(true);

    try {
      await api.post("/library/documents", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      setMessage("Document uploaded.");
      setTitle("");
      setCategory("General");
      setFile(null);
      await loadDocuments();
    } catch (requestError: any) {
      setError(
        requestError?.response?.data?.detail || "Upload failed."
      );
    } finally {
      setWorking(false);
    }
  }

  async function download(id: number) {
    setError("");
    setMessage("");

    try {
      const response = await api.get(`/library/documents/${id}/download`, {
        responseType: "blob",
      });

      const document = documents.find((item) => item.id === id);
      const originalName = document?.filename || "";
      const extension = originalName.includes(".")
        ? originalName.slice(originalName.lastIndexOf("."))
        : "";

      const filename = `${document?.title || `document-${id}`}${extension}`;

      const blob = new Blob([response.data]);
      const url = window.URL.createObjectURL(blob);
      const link = window.document.createElement("a");
      link.href = url;
      link.download = filename;
      window.document.body.appendChild(link);
      link.click();
      window.document.body.removeChild(link);
      window.URL.revokeObjectURL(url);

      setMessage("Download started.");
    } catch (requestError: any) {
      console.error("Legal Library download failed:", requestError);
      setError(
        requestError?.response?.data?.detail ||
          requestError?.message ||
          "Download failed."
      );
    }
  }

  async function remove(id: number) {
    if (!confirm("Delete this document?")) return;

    await api.delete(`/library/documents/${id}`);
    await loadDocuments();
  }

  return (
    <>
      <header className="page-header">
        <div>
          <div className="eyebrow">Knowledge Base</div>
          <h1>Legal Library</h1>
          <p className="page-description">
            Upload, download and manage vetted legal reference documents.
          </p>
        </div>
      </header>

      <section className="card" style={{ marginBottom: 24 }}>
        <h2>Upload document</h2>

        <form onSubmit={upload}>
          <div className="grid">
            <div>
              <label>Title</label>
              <input
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                placeholder="Document title"
              />
            </div>

            <div>
              <label>Category</label>
              <input
                value={category}
                onChange={(event) => setCategory(event.target.value)}
              />
            </div>

            <div>
              <label>File</label>
              <input
                type="file"
                accept=".pdf,.doc,.docx,.txt,.md"
                onChange={(event) =>
                  setFile(event.target.files?.[0] || null)
                }
                required
              />
            </div>
          </div>

          {error && <p style={{ color: "#b91c1c" }}>{error}</p>}
          {message && <p style={{ color: "#15803d" }}>{message}</p>}

          <button type="submit" disabled={working}>
            {working ? "Uploading..." : "Upload"}
          </button>
        </form>
      </section>

      <section className="card">
        <h2>Library documents</h2>

        <table className="table">
          <thead>
            <tr>
              <th>Title</th>
              <th>Category</th>
              <th>Uploaded by</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {documents.map((document) => (
              <tr key={document.id}>
                <td>{document.title}</td>
                <td>{document.category}</td>
                <td>{document.uploaded_by}</td>
                <td>
                  <button
                    type="button"
                    className="button-secondary"
                    onClick={() => download(document.id)}
                  >
                    Download
                  </button>

                  <button
                    type="button"
                    className="button-secondary"
                    style={{ marginLeft: 8 }}
                    onClick={() => remove(document.id)}
                  >
                    Delete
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
