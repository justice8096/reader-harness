// Assemble harness/thorium/public from the shared fixtures and the
// locale files that ship with Thorium Web (it loads /locales/<lng>/<ns>.json).
import { cp, rm, mkdir } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'

const here = new URL('.', import.meta.url)
const pub = fileURLToPath(new URL('public/', here))
await rm(pub, { recursive: true, force: true })
await mkdir(pub, { recursive: true })
await cp(fileURLToPath(new URL('../../fixtures/dist/', here)), pub, { recursive: true })
await cp(fileURLToPath(new URL('node_modules/@edrlab/thorium-web/dist/locales/', here)), `${pub}locales`, { recursive: true })
console.log(`public/ ready at ${pub}`)
