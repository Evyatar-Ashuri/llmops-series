import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig, loadEnv } from "vite";

const BACKEND_TARGET = "http://localhost:8000";

const API_PROXY_PATHS = ["/auth", "/users", "/sessions", "/upload", "/chat", "/health"];

export default defineConfig(({ mode }) => {
  loadEnv(mode, process.cwd(), "VITE_");

  const proxy = Object.fromEntries(
    API_PROXY_PATHS.map((path) => [
      path,
      {
        target: BACKEND_TARGET,
        changeOrigin: true,
      },
    ]),
  );

  return {
    plugins: [react(), tailwindcss()],
    server: {
      port: 5173,
      proxy,
    },
  };
});
