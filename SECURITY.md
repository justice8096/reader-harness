# Security Policy

## Supported versions

| Version | Supported |
|---------|-----------|
| 0.1.x   | Yes, current |

## Reporting a vulnerability

Please do not open a public GitHub issue for a security problem.

Use GitHub private vulnerability reporting on this repository (Security tab, "Report a vulnerability"), or email **justice8096@gmail.com** with "SECURITY" in the subject.

You should get a reply within two days. We will work with you on a fix before anything is made public.

## What this project does to stay safe

- Base images are pinned by digest. The KOReader AppImage and the calibre build are checked against pinned SHA-256 hashes.
- npm dependencies are locked with `package-lock.json` files and checked with `npm audit`.
- CycloneDX SBOMs for the npm parts are in `sbom/`.
- Dev-mode ports listen only on the local machine unless you set `RH_BIND`. The dev views have no password, so only open them on a trusted network.
- The GitHub workflow runs with read-only repository permissions.
