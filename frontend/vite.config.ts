import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  preview: {
    host: true,
    port: 3000,
    strictPort: true,
    allowedHosts: ['jabinstallations.com', 'www.jabinstallations.com', '.jabinstallations.com', 'login.assayer.quest', 'login.assayer.quest', 'assayer.quest', 'www.assayer.quest'],
  },
  server: {
    host: true,
    port: 3000,
    allowedHosts: [
      "jabinstallations.com",
      "www.jabinstallations.com",
      ".jabinstallations.com",
      "login.assayer.quest",
      "login.assayer.quest",
    ],
  },
});
