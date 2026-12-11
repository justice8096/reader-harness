import { defineConfig } from 'vite'
import { fileURLToPath } from 'node:url'

const repo = fileURLToPath(new URL('../..', import.meta.url))

export default defineConfig({
  // Sample books are served from fixtures/dist at the site root.
  publicDir: fileURLToPath(new URL('../../fixtures/dist', import.meta.url)),
  server: { fs: { allow: [repo] } },
  build: { target: 'es2022', outDir: 'dist', emptyOutDir: true },
})
