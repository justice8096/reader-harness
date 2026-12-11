# Supply Chain Audit: reader-harness

**Date:** 2026-12-11

## Inventory

| Component | Source | Pinning | Integrity check |
|---|---|---|---|
| Web image base | `mcr.microsoft.com/playwright:v1.66.0-noble` | tag + digest | digest |
| KOReader / calibre image base | `ubuntu:24.04` | tag + digest | digest |
| KOReader | GitHub release AppImage v2026.07.1 | version | SHA-256 |
| calibre | download.calibre-ebook.com 9.20.0 `.txz` | version | SHA-256 |
| npm (root) | playwright 1.66.0 | exact + lockfile | lockfile integrity |
| npm (foliate harness) | foliate-js 1.0.1, vite 7.3.8 | exact + lockfile | lockfile integrity |
| npm (Thorium harness) | @edrlab/thorium-web 1.7.0 and peers | ranges + lockfile + overrides | lockfile integrity |
| apt packages | Ubuntu archive | not pinned | apt signatures |
| GitHub Actions | checkout@v4, upload-artifact@v4 | tag | none |

## Vulnerabilities

`npm audit` before fixes: foliate 1 high; Thorium 7 (1 critical, 4 high, 1 moderate, 1 low).
After fixes: **0 in all three lockfiles.**

The critical and three of the high findings (Next.js, sharp, postcss) come from Thorium Web listing Next.js as a dependency for its `./next` export. This harness never imports it. They are patched with npm `overrides` anyway, so the installed tree is clean. i18next and i18next-http-backend were raised to fixed majors; the Thorium harness still passes with them.

## SBOM

CycloneDX 1.5 files in `sbom/`: `root.cdx.json`, `foliate.cdx.json`, `thorium.cdx.json`. Generated with full dependency trees (dev dependencies included, since Vite and Playwright run in the harness).

Not covered by SBOM: the KOReader AppImage, the calibre build and apt packages. They are pinned and hash-checked instead.

## CI/CD

- Workflow permission `contents: read`. No secrets used.
- CI checks that `fixtures/dist` matches a fresh build of `fixtures/build.py`.
- CI uploads `out/` as an artifact for 14 days.

## SLSA

Level 1: scripted build (`./rh build`), provenance not signed. Level 2 would need signed provenance from the GitHub-hosted build.

## Open items

1. Pin GitHub Actions to commit SHAs (low; see SAST F-6).
2. Pin apt package versions if bit-for-bit image rebuilds become important.
3. Thorium Web declares `preinstall: npx only-allow pnpm`. npm 11 skips install scripts not on its allow list, so it does not run. If a future npm runs it, the install fails loudly; switch that harness to pnpm then.

---

# Re-audit: number-readback (2026-12-11)

- No new runtime dependencies. The tool uses only each language's standard library.
- New test-only use of the `n8nio/n8n:latest` image on rogue to run the n8n sample (n8n 3.5.6). It is not part of the harness images or CI. Pin it by digest if it becomes a CI step.
- `npm audit`: unchanged, 0 vulnerabilities.
- SBOMs unchanged (no dependency changes).
