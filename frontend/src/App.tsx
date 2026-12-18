import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import {
  BrowserRouter,
  NavLink,
  Navigate,
  Route,
  Routes,
  useNavigate,
} from "react-router-dom";
import api from "./services/api";
import Assay from "./pages/Assay";
import Backups from "./pages/Backups";
import Dashboard from "./pages/Dashboard";
import LegalSearch from "./pages/LegalSearch";
import Library from "./pages/Library";
import Login from "./pages/Login";
import Reports from "./pages/Reports";
import Services from "./pages/Services";
import Users from "./pages/Users";
import { logout } from "./services/auth";

function Layout({ children }: { children: ReactNode }) {
  const navigate = useNavigate();
  const [role, setRole] = useState<string | null>(null);

  useEffect(() => {
    async function loadProfile() {
      try {
        const response = await api.get("/auth/me");
        setRole(response.data.role || "viewer");
      } catch {
        setRole("viewer");
      }
    }

    loadProfile();
  }, []);

  const isAdmin = role === "admin";

  function handleLogout() {
    logout();
    navigate("/");
  }

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">A</div>
          <div>
            <div className="brand-name">Assayer</div>
            <div className="brand-sub">Legal Intelligence</div>
          </div>
        </div>

        <nav className="nav">
          <NavLink className="nav-link" to="/dashboard">
            Dashboard
          </NavLink>

          <NavLink className="nav-link" to="/assay">
            Assay Engine
          </NavLink>

          <NavLink className="nav-link" to="/library">
            Legal Library
          </NavLink>

          <NavLink className="nav-link" to="/legal-search">
            Legal Search
          </NavLink>

          {isAdmin && (
            <NavLink className="nav-link" to="/users">
              User Management
            </NavLink>
          )}

          <NavLink className="nav-link" to="/reports">
            Reports
          </NavLink>

          {isAdmin && (
            <NavLink className="nav-link" to="/backups">
              Backups
            </NavLink>
          )}
          {isAdmin && (
            <NavLink className="nav-link" to="/services">
              Services
            </NavLink>
          )}
        </nav>

        <div className="sidebar-footer">
          <button
            type="button"
            onClick={handleLogout}
            style={{
              background: "rgba(255,255,255,0.12)",
              color: "#ffffff",
              marginBottom: 14,
            }}
          >
            Logout
          </button>

          Assayer Enterprise
          <br />
          Secure legal document platform
        </div>
      </aside>

      <main className="main">{children}</main>
    </div>
  );
}

function AdminRoute({ children }: { children: ReactNode }) {
  const [role, setRole] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function checkAdmin() {
      try {
        const response = await api.get("/auth/me");
        setRole(response.data.role || "viewer");
      } catch {
        setRole("viewer");
      } finally {
        setLoading(false);
      }
    }

    checkAdmin();
  }, []);

  if (loading) {
    return (
      <div className="main" style={{ padding: 40 }}>
        Checking permissions...
      </div>
    );
  }

  if (role !== "admin") {
    return <Navigate to="/dashboard" replace />;
  }

  return <>{children}</>;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Login />} />

        <Route
          path="/dashboard"
          element={
            <Layout>
              <Dashboard />
            </Layout>
          }
        />

        <Route
          path="/assay"
          element={
            <Layout>
              <Assay />
            </Layout>
          }
        />

        <Route
          path="/library"
          element={
            <Layout>
              <Library />
            </Layout>
          }
        />

        <Route
          path="/legal-search"
          element={
            <Layout>
              <LegalSearch />
            </Layout>
          }
        />

        <Route
          path="/users"
          element={
            <AdminRoute>
              <Layout>
                <Users />
              </Layout>
            </AdminRoute>
          }
        />

        <Route
          path="/reports"
          element={
            <Layout>
              <Reports />
            </Layout>
          }
        />

        <Route
          path="/backups"
          element={
            <AdminRoute>
              <Layout>
                <Backups />
              </Layout>
            </AdminRoute>
          }
        />
        <Route
          path="/services"
          element={
            <AdminRoute>
              <Layout>
                <Services />
              </Layout>
            </AdminRoute>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}
