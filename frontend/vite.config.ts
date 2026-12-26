import path from 'node:path'

import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: { '@': path.resolve(import.meta.dirname, './src') },
  },
  server: {
    // Each client is reached on its own domain (see README); allow them all in dev.
    allowedHosts: true,
    // The browser sees a single origin, so the API needs no CORS setup.
    proxy: {
      '/api': 'http://localhost:8787',
      // Uploaded product images.
      '/media': 'http://localhost:8787',
    },
  },
})
