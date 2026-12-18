import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch((error) => {
      console.warn("Service worker registration failed:", error);
    });
  });
}


// ASSAYER_IDLE_LOGOUT_START
(function enableAssayerIdleLogout() {
  const IDLE_TIMEOUT_MS = 5 * 60 * 1000;
  let idleTimer: ReturnType<typeof setTimeout> | null = null;

  const clearSessionAndRedirect = async () => {
    try {
      await fetch("/api/auth/logout", {
        method: "POST",
        credentials: "include",
      });
    } catch (error) {
      console.warn("Logout request failed:", error);
    }

    try {
      const localStorageKeys = Object.keys(localStorage);
      for (const key of localStorageKeys) {
        const normalized = key.toLowerCase();
        if (
          normalized.includes("token") ||
          normalized.includes("auth") ||
          normalized.includes("user") ||
          normalized.includes("session")
        ) {
          localStorage.removeItem(key);
        }
      }

      sessionStorage.clear();
    } catch (error) {
      console.warn("Unable to clear stored session:", error);
    }

    if (!window.location.pathname.startsWith("/login")) {
      window.location.href = "/login";
    }
  };

  const resetIdleTimer = () => {
    if (idleTimer) {
      clearTimeout(idleTimer);
    }

    idleTimer = setTimeout(clearSessionAndRedirect, IDLE_TIMEOUT_MS);
  };

  const activityEvents = [
    "mousemove",
    "mousedown",
    "keydown",
    "scroll",
    "touchstart",
    "touchmove",
    "click"
  ];

  activityEvents.forEach((event) => {
    window.addEventListener(event, resetIdleTimer, { passive: true });
  });

  resetIdleTimer();
})();
// ASSAYER_IDLE_LOGOUT_END
