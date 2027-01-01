import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwind from "@tailwindcss/vite";
export default defineConfig({
  plugins: [react(), tailwind()],
  server: { host: "127.0.0.1", proxy: { "/api/": "http://127.0.0.1:58000" } },
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes("/node_modules/")) {
            if (/recharts|d3-|victory-vendor/.test(id)) return "charts";
            return "vendor";
          }
        },
      },
    },
  },
  test: { environment: "jsdom", include: ["src/**/*.test.*"] },
});
