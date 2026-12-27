import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // Fixed port: Keycloak only accepts redirects to http://localhost:5173.
  // /api goes to the backend, so the browser sees one origin and needs no CORS.
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
  // Vitest: tests run in jsdom, a browser DOM simulated in Node.
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    css: true,
  },
});
