import { FormEvent, useState } from "react";
import QRCode from "qrcode";
import { login } from "../services/auth";

export default function Login() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [mfaCode, setMfaCode] = useState("");
  const [enrolling, setEnrolling] = useState(false);
  const [awaitingCode, setAwaitingCode] = useState(false);
  const [qrImage, setQrImage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setLoading(true);

    try {
      const result = await login(username, password, mfaCode);

      if (result.mfa_enrollment_required) {
        const qr = await QRCode.toDataURL(result.otpauth_uri, {
          width: 220,
          margin: 1,
          color: {
            dark: "#0b2545",
            light: "#ffffff",
          },
        });

        setQrImage(qr);
        setEnrolling(true);
        setMfaCode("");
        return;
      }

      window.location.href = "/dashboard";
    } catch (requestError: any) {
      const detail = requestError?.response?.data?.detail;

      if (detail === "Invalid MFA code") {
        setAwaitingCode(true);
        setError("Enter the 6-digit code from your authenticator app.");
      } else {
        setError(detail || "Login failed.");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-wrap">
      <div className="auth-card">
        <div className="auth-logo">A</div>

        {enrolling ? (
          <>
            <h1 className="auth-title">Set up MFA</h1>
            <p className="auth-sub">
              Scan this QR code with your authenticator app, then enter the
              current 6-digit code.
            </p>

            {qrImage && (
              <div style={{ textAlign: "center", marginBottom: 20 }}>
                <img
                  src={qrImage}
                  alt="MFA QR code"
                  style={{
                    borderRadius: 12,
                    border: "1px solid #d8e3f5",
                  }}
                />
              </div>
            )}
          </>
        ) : (
          <>
            <h1 className="auth-title">Assayer Enterprise</h1>
            <p className="auth-sub">
              Secure access to legal document analysis and compliance
              workflows.
            </p>
          </>
        )}

        <form onSubmit={submit}>
          {!enrolling && (
            <>
              <label>Username</label>
              <input
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                autoComplete="username"
                required
              />

              <label>Password</label>
              <input
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                autoComplete="current-password"
                required
              />
            </>
          )}

          {(enrolling || awaitingCode) && (
            <>
              <label>Authentication code</label>
              <input
                value={mfaCode}
                onChange={(event) => setMfaCode(event.target.value)}
                inputMode="numeric"
                autoComplete="one-time-code"
                required
              />
            </>
          )}

          {error && <p style={{ color: "#b91c1c" }}>{error}</p>}

          <button type="submit" disabled={loading}>
            {loading
              ? "Verifying..."
              : enrolling
                ? "Confirm and sign in"
                : "Continue"}
          </button>
        </form>

        <p
          style={{
            marginTop: 24,
            fontSize: 12,
            textAlign: "center",
            color: "#6b7280",
          }}
        >
          Declaration timestamped on Bitcoin (OpenTimestamps):{" "}
          <a
            href="/proof/vitalicet-declaration.txt"
            target="_blank"
            rel="noopener noreferrer"
          >
            text
          </a>{" "}
          &middot;{" "}
          <a
            href="/proof/vitalicet-declaration.txt.ots"
            target="_blank"
            rel="noopener noreferrer"
          >
            proof (.ots)
          </a>
        </p>
      </div>
    </div>
  );
}
