import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The relative base keeps the built assets working when Electron loads
// dist/index.html from the file system.
export default defineConfig({
  base: "./",
  plugins: [react()],
  server: {
    port: 5176,
    strictPort: true,
  },
});
