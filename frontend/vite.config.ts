import { Agent } from 'node:http'
import path from 'node:path'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { VitePWA } from 'vite-plugin-pwa'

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
  plugins: [
    react(),
    tailwindcss(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['favicon.svg'],
      manifest: {
        name: 'Veto — gestion vétérinaire',
        short_name: 'Veto',
        description: 'Gestion de stock et de vente de produits vétérinaires.',
        lang: 'fr',
        start_url: '/',
        display: 'standalone',
        background_color: '#FAFAF7',
        theme_color: '#1F6F5C',
        icons: [
          { src: '/icone-192.png', sizes: '192x192', type: 'image/png' },
          { src: '/icone-512.png', sizes: '512x512', type: 'image/png' },
          {
            src: '/icone-512.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'maskable',
          },
        ],
      },
      workbox: {
        // Le shell est mis en cache pour que l'application s'ouvre sur une
        // connexion instable. Les sous-ensembles de polices non latins sont
        // exclus : ils pèsent ~100 ko que cette interface n'affichera jamais.
        globPatterns: ['**/*.{js,css,html,svg,woff2}'],
        globIgnores: ['**/*-{cyrillic,cyrillic-ext,greek,greek-ext,vietnamese}-*.woff2'],
        // Les appels d'API ne sont jamais servis depuis le cache : afficher un
        // stock ou un total périmé serait pire que d'afficher une erreur.
        navigateFallbackDenylist: [/^\/api\//],
        runtimeCaching: [],
      },
    }),
  ],
  resolve: {
    alias: { '@': path.resolve(import.meta.dirname, './src') },
  },
  build: {
    rollupOptions: {
      output: {
        // Vite 8 s'appuie sur rolldown : le découpage se déclare en groupes,
        // pas via l'ancien `manualChunks` de Rollup.
        //
        // Le socle (React, routeur, requêtes, motion) change rarement. Le
        // séparer du code applicatif permet au navigateur de le garder en cache
        // d'un déploiement à l'autre, ce qui compte sur une connexion lente.
        advancedChunks: {
          groups: [
            {
              name: 'socle',
              test: /node_modules[\\/](react|react-dom|react-router)[\\/]/,
            },
            {
              name: 'donnees',
              test: /node_modules[\\/](@tanstack[\\/]react-query|axios)[\\/]/,
            },
            { name: 'motion', test: /node_modules[\\/](motion|framer-motion)[\\/]/ },
          ],
        },
      },
    },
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
