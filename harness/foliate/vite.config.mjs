import { defineConfig } from 'vite'
import { fileURLToPath } from 'node:url'

const repo = fileURLToPath(new URL('../..', import.meta.url))

// foliate-js/pdf.js finds PDF.js with new URL(`vendor/pdfjs/${path}`, import.meta.url).
// Vite reads that template as a file pattern and fails the build. Rewriting it
// to plain string joining leaves the URL to be resolved at run time, against
// the copy that prepare-public.mjs puts in public/assets/vendor/pdfjs.
const foliatePdfUrls = {
  name: 'foliate-pdf-urls',
  enforce: 'pre',
  transform(code, id) {
    if (!id.replace(/\\/g, '/').endsWith('foliate-js/pdf.js')) return null
    const out = code.replace('new URL(`vendor/pdfjs/${path}`, import.meta.url)', "new URL('vendor/pdfjs/' + path, import.meta.url)")
    if (out === code) this.error('foliate-pdf-urls: expected pattern not found in foliate-js/pdf.js; check the pinned version')
    return { code: out, map: null }
  },
}

export default defineConfig({
  plugins: [foliatePdfUrls],
  // Sample books and PDF.js files are copied into public/ by prepare-public.mjs.
  publicDir: fileURLToPath(new URL('public', import.meta.url)),
  server: { fs: { allow: [repo] } },
  build: { target: 'es2022', outDir: 'dist', emptyOutDir: true },
})
