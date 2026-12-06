import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// In development the API runs on :8000; the proxy keeps web and API on one origin,
// so the HttpOnly SameSite=Strict session cookie works without CORS.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { '/api': { target: process.env.TEXEYE_API_URL ?? 'http://localhost:8000', changeOrigin: false } },
  },
});
