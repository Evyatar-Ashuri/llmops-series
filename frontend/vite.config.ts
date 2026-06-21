import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig, loadEnv, type ProxyOptions } from "vite";
import type { IncomingMessage } from "node:http";

const BACKEND_TARGET = "http://localhost:8000";

const API_PROXY_PATHS = ["/auth", "/users", "/sessions", "/upload", "/health"];

function isSpaDocumentRequest(req: IncomingMessage): boolean {
  return req.method === "GET" && (req.headers.accept?.includes("text/html") ?? false);
}

export default defineConfig(({ mode }) => {
  loadEnv(mode, process.cwd(), "VITE_");

  const proxy: Record<string, ProxyOptions> = Object.fromEntries(
    API_PROXY_PATHS.map((path) => [
      path,
      {
        target: BACKEND_TARGET,
        changeOrigin: true,
      },
    ]),
  );

  proxy["/chat"] = {
    target: BACKEND_TARGET,
    changeOrigin: true,
    bypass(req) {
      if (req.method === "POST") {
        return undefined;
      }

      if (isSpaDocumentRequest(req)) {
        return "/index.html";
      }

      if (req.method === "GET") {
        return "/index.html";
      }

      return undefined;
    },
  };

  return {
    plugins: [react(), tailwindcss()],
    server: {
      port: 5173,
      proxy,
    },
  };
});
