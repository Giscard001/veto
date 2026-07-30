import path from 'node:path'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

const PROXY_API = {
  '/api': {
    target: 'http://localhost:8000',
    changeOrigin: true,
  },
}

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: { '@': path.resolve(import.meta.dirname, './src') },
  },
  server: {
    port: 5173,
    // Le front appelle `/api/...` en relatif : même origine en développement,
    // donc pas de préflight CORS ni d'URL d'API à gérer côté client.
    proxy: PROXY_API,
  },
  // Même proxy pour `vite preview`, sinon le build de production ne peut pas
  // être essayé contre l'API locale.
  preview: {
    port: 4173,
    proxy: PROXY_API,
  },
})
