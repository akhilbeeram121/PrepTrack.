import { realpathSync } from "node:fs";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The dev server only listens on loopback and proxies the API to Django (also loopback).
export default defineConfig(({ command }) => ({
  plugins: [react(), tailwindcss()],
  base: command === "build" ? "/static/" : "/",
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    // Fonts resolve through the shared Windows node_modules junction.
    fs: { allow: [process.cwd(), realpathSync("node_modules/@fontsource-variable")] },
    watch: { ignored: ["**/.tutor-test-*/**", "**/tsconfig.tsbuildinfo"] },
    proxy: {
      "/api": { target: "http://127.0.0.1:8000", changeOrigin: false },
    },
  },
  preview: { host: "127.0.0.1", port: 4173 },
  build: {
    outDir: "dist",
    emptyOutDir: true,
    chunkSizeWarningLimit: 900,
    rollupOptions: {
      output: {
        manualChunks: {
          charts: ["recharts"],
          motion: ["framer-motion"],
          vendor: ["react", "react-dom", "react-router", "@tanstack/react-query"],
        },
      },
    },
  },
}));
