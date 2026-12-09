import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig, loadEnv, type ProxyOptions } from "vite";
import type { IncomingMessage } from "node:http";

const API_PROXY_PATHS = ["/auth", "/users", "/sessions", "/upload", "/health"];

function isSpaDocumentRequest(req: IncomingMessage): boolean {
  return req.method === "GET" && (req.headers.accept?.includes("text/html") ?? false);
}

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "VITE_");

  const backendTarget =
    env.VITE_PROXY_TARGET || "http://localhost:8000";

  const proxy: Record<string, ProxyOptions> = Object.fromEntries(
    API_PROXY_PATHS.map((path) => [
      path,
      {
        target: backendTarget,
        changeOrigin: true,
      },
    ]),
  );

  proxy["/chat"] = {
    target: backendTarget,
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
      strictPort: true,
      proxy,
    },
  };
});
