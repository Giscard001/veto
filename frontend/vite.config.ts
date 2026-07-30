import { Agent } from 'node:http'
import path from 'node:path'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// Le serveur de développement de Django ouvre un thread par connexion TCP, et
// le cache de connexions de Django est propre à chaque thread. Sans keep-alive,
// le proxy ouvre une connexion neuve à chaque appel, ce qui force une poignée de
// main TLS vers Supabase à chaque fois : mesuré à ~750 ms perdus par requête.
// En réutilisant la connexion, le thread — et donc la connexion base — persiste.
const agentPersistant = new Agent({ keepAlive: true })

const PROXY_API = {
  '/api': {
    // `127.0.0.1` et non `localhost` : sous Windows, Node résout `localhost`
    // en IPv6 `::1` en premier, alors que le serveur Django n'écoute qu'en IPv4.
    target: 'http://127.0.0.1:8000',
    changeOrigin: true,
    agent: agentPersistant,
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
