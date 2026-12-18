import { FormEvent, useEffect, useState } from "react";
import QRCode from "qrcode";
import api from "../services/api";

type AppUser = {
  id: number;
  username: string;
  role: string;
  active: boolean;
  mfa_enabled: boolean;
};

export default function Users() {
  const [users, setUsers] = useState<AppUser[]>([]);
  const [selectedUserId, setSelectedUserId] = useState<number | null>(null);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("viewer");
  const [qrImage, setQrImage] = useState("");
  const [mfaCode, setMfaCode] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [working, setWorking] = useState(false);

  const selectedUser = users.find((user) => user.id === selectedUserId);

  async function loadUsers() {
    try {
      const response = await api.get("/admin/users");
      setUsers(response.data);
    } catch {
      setError("Unable to load users.");
    }
  }

  useEffect(() => {
    loadUsers();
  }, []);

  async function createUser(event: FormEvent) {
    event.preventDefault();
    setError("");
    setMessage("");
    setWorking(true);

    try {
      await api.post("/admin/users", { username, password, role });
      setMessage(`User ${username} created.`);
      setUsername("");
      setPassword("");
      setRole("viewer");
      await loadUsers();
    } catch (requestError: any) {
      setError(requestError?.response?.data?.detail || "Unable to create user.");
    } finally {
      setWorking(false);
    }
  }

  async function editRole(user: AppUser) {
    const newRole = prompt(
      `Enter role for ${user.username}`,
      user.role
    );

    if (!newRole) return;

    await api.put(`/admin/users/${user.id}/role`, { role: newRole });
    await loadUsers();
  }

  async function resetPassword(user: AppUser) {
    const newPassword = prompt(`Enter new password for ${user.username}`);

    if (!newPassword) return;

    try {
      await api.put(`/admin/users/${user.id}/password`, {
        password: newPassword,
      });
      setMessage(`Password reset for ${user.username}.`);
    } catch (requestError: any) {
      setError(requestError?.response?.data?.detail || "Password reset failed.");
    }
  }

  async function toggleActive(user: AppUser) {
    await api.put(`/admin/users/${user.id}/status`);
    await loadUsers();
  }

  async function deleteUser(user: AppUser) {
    if (!confirm(`Delete ${user.username}?`)) return;

    try {
      await api.delete(`/admin/users/${user.id}`);
      setSelectedUserId(null);
      await loadUsers();
    } catch (requestError: any) {
      setError(requestError?.response?.data?.detail || "Delete failed.");
    }
  }

  async function setupMfa() {
    if (!selectedUser) return;

    setWorking(true);
    setError("");
    setMessage("");

    try {
      const response = await api.post(
        `/admin/users/${selectedUser.id}/mfa/setup`
      );

      const qr = await QRCode.toDataURL(response.data.otpauth_uri, {
        width: 220,
        margin: 1,
      });

      setQrImage(qr);
      setMessage(`Scan the QR code for ${selectedUser.username}.`);
    } catch {
      setError("Unable to start MFA setup.");
    } finally {
      setWorking(false);
    }
  }

  async function confirmMfa(event: FormEvent) {
    event.preventDefault();

    if (!selectedUser) return;

    try {
      const response = await api.post(
        `/admin/users/${selectedUser.id}/mfa/confirm`,
        { mfa_code: mfaCode }
      );

      setMessage(response.data.message);
      setQrImage("");
      setMfaCode("");
      await loadUsers();
    } catch (requestError: any) {
      setError(requestError?.response?.data?.detail || "Invalid MFA code.");
    }
  }

  async function resetMfa() {
    if (!selectedUser) return;

    await api.post(`/admin/users/${selectedUser.id}/mfa/reset`);
    setQrImage("");
    setMfaCode("");
    await loadUsers();
  }

  return (
    <>
      <header className="page-header">
        <div>
          <div className="eyebrow">Administration</div>
          <h1>User Management</h1>
          <p className="page-description">
            Add, edit, disable, delete and manage MFA for platform users.
          </p>
        </div>
      </header>

      <section className="card" style={{ marginBottom: 24 }}>
        <h2>Add user</h2>

        <form onSubmit={createUser}>
          <div className="grid">
            <div>
              <label>Username</label>
              <input
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                required
              />
            </div>

            <div>
              <label>Password</label>
              <input
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
            </div>

            <div>
              <label>Role</label>
              <select
                value={role}
                onChange={(event) => setRole(event.target.value)}
                style={{
                  width: "100%",
                  height: 46,
                  borderRadius: 10,
                  border: "1px solid #d8e3f5",
                  background: "#fbfdff",
                  padding: "0 14px",
                  marginBottom: 18,
                }}
              >
                <option value="viewer">Viewer</option>
                <option value="reviewer">Reviewer</option>
                <option value="auditor">Auditor</option>
                <option value="admin">Administrator</option>
              </select>
            </div>
          </div>

          {error && <p style={{ color: "#b91c1c" }}>{error}</p>}
          {message && <p style={{ color: "#15803d" }}>{message}</p>}

          <button type="submit" disabled={working}>
            Add User
          </button>
        </form>
      </section>

      <section className="card" style={{ marginBottom: 24 }}>
        <h2>Users</h2>

        <table className="table">
          <thead>
            <tr>
              <th>Select</th>
              <th>User</th>
              <th>Role</th>
              <th>Status</th>
              <th>MFA</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {users.map((user) => (
              <tr key={user.id}>
                <td>
                  <input
                    type="radio"
                    name="selected-user"
                    checked={selectedUserId === user.id}
                    onChange={() => {
                      setSelectedUserId(user.id);
                      setQrImage("");
                      setMfaCode("");
                    }}
                  />
                </td>
                <td>{user.username}</td>
                <td>
                  <span className="badge badge-admin">{user.role}</span>
                </td>
                <td>
                  <span
                    className={
                      user.active ? "badge badge-active" : "badge badge-inactive"
                    }
                  >
                    {user.active ? "Active" : "Disabled"}
                  </span>
                </td>
                <td>{user.mfa_enabled ? "Enabled" : "Not enabled"}</td>
                <td>
                  <button
                    type="button"
                    className="button-secondary"
                    onClick={() => editRole(user)}
                  >
                    Edit
                  </button>

                  <button
                    type="button"
                    className="button-secondary"
                    style={{ marginLeft: 6 }}
                    onClick={() => resetPassword(user)}
                  >
                    Password
                  </button>

                  <button
                    type="button"
                    className="button-secondary"
                    style={{ marginLeft: 6 }}
                    onClick={() => toggleActive(user)}
                  >
                    {user.active ? "Disable" : "Enable"}
                  </button>

                  <button
                    type="button"
                    className="button-secondary"
                    style={{ marginLeft: 6 }}
                    onClick={() => deleteUser(user)}
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {selectedUser && (
        <section className="card">
          <h2>MFA for {selectedUser.username}</h2>

          <p>
            Current status:{" "}
            <strong>
              {selectedUser.mfa_enabled ? "Enabled" : "Not enabled"}
            </strong>
          </p>

          <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
            <button
              type="button"
              className="button-secondary"
              onClick={setupMfa}
              disabled={working}
            >
              {selectedUser.mfa_enabled ? "Regenerate MFA" : "Add MFA"}
            </button>

            {selectedUser.mfa_enabled && (
              <button
                type="button"
                className="button-secondary"
                onClick={resetMfa}
              >
                Reset MFA
              </button>
            )}
          </div>

          {qrImage && (
            <div style={{ marginTop: 24 }}>
              <img
                src={qrImage}
                alt={`MFA QR code for ${selectedUser.username}`}
                style={{
                  borderRadius: 12,
                  border: "1px solid #d8e3f5",
                }}
              />

              <form onSubmit={confirmMfa} style={{ marginTop: 20 }}>
                <label>Enter current 6-digit code</label>
                <input
                  value={mfaCode}
                  onChange={(event) => setMfaCode(event.target.value)}
                  inputMode="numeric"
                  required
                />

                <button type="submit">Confirm MFA</button>
              </form>
            </div>
          )}
        </section>
      )}
    </>
  );
}
