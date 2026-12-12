// Assemble harness/foliate/public: the shared sample books, plus the PDF.js
// files that foliate-js's pdf.js loads by a path relative to itself
// (vendor/pdfjs/...). After bundling, that file lives in assets/, so the
// PDF.js files go to assets/vendor/pdfjs/.
import { cp, rm, mkdir } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'

const here = new URL('.', import.meta.url)
const pub = fileURLToPath(new URL('public/', here))
await rm(pub, { recursive: true, force: true })
await mkdir(pub, { recursive: true })
await cp(fileURLToPath(new URL('../../fixtures/dist/', here)), pub, { recursive: true })
await cp(fileURLToPath(new URL('node_modules/foliate-js/vendor/pdfjs/', here)), `${pub}assets/vendor/pdfjs`, { recursive: true })
console.log(`public/ ready at ${pub}`)
