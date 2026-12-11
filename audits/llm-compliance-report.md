# LLM Compliance & Transparency Report
## reader-harness

**Report Date:** 2026-12-11
**Project:** reader-harness (Claude-assisted development)
**Framework:** EU AI Act Art. 25, OWASP LLM Top 10 2025, NIST SP 800-218A
**Audit Type:** POST-FIX re-audit after number-readback (first audit earlier the same day)

## Executive Summary

**Overall score: 85/100 (GOOD).**

| Dimension | Before | After | Delta |
|---|---|---|---|
| 3. Risk Classification | 90 | 90 | +5 (property test found and closed a real digit-loss risk) |
| 7. Incident Response | 90 | 90 | +5 (flaky baseline traced to cause and guarded) |
| 8. Bias Assessment | 65 | 65 | +10 (measured: 0 of 60,000 numbers misread; 3 languages agree on 10,000) |

reader-harness contains no AI model. It is test infrastructure that Claude built under Justice's direction. The scores below rate how the project was built and documented, and how safely it runs.

| Dimension | Score |
|---|---|
| 1. System Transparency | 90 |
| 2. Training Data Disclosure | 70 |
| 3. Risk Classification | 90 |
| 4. Supply Chain Security | 85 |
| 5. Consent & Authorization | 90 |
| 6. Sensitive Data Handling | 95 |
| 7. Incident Response | 90 |
| 8. Bias Assessment | 65 |
| **Overall (mean)** | **85** |

## Dimensions

**1. System Transparency (90).** Every commit carries a `Co-Authored-By: Claude` trailer and a session link. The README has a "How this was built" section. The audit reports state the split.

**2. Training Data Disclosure (70).** Sources are named where they matter: KOReader and calibre APIs were read from the shipped source and the calibre plugin manual; the Thorium Web API was read from the published package. The model is named in commit trailers. Versions of those sources are pinned in the Dockerfiles. No external datasets are used.

**3. Risk Classification (85).** Every finding has a CWE, a severity and a status (see `cwe-mapping.md`). Severity was checked against the actual exposure; for example, the Next.js critical advisory was recorded as present but unreachable, and patched anyway.

**4. Supply Chain Security (85).** Digests and SHA-256 pins on all downloaded binaries, lockfiles, 0 npm vulnerabilities, CycloneDX SBOMs, read-only CI. Not higher because Actions are pinned by tag and provenance is unsigned (SLSA L1).

**5. Consent & Authorization (90).** Nothing runs on its own. Tests and dev servers start only on `./rh`. Dev views are local-only until the user sets `RH_BIND`. The calibre plugin is set never to run on import or conversion.

**6. Sensitive Data Handling (95).** No secrets, no personal data. The sample book is synthetic. Results contain only sample text.

**7. Incident Response (85).** SECURITY.md gives a private reporting route. Failures are loud: non-zero exit codes, per-item error text ("wanted 12, range covers 2."), pink diff images. The checker itself is tested (`./rh selftest`).

**8. Bias Assessment (65).** Since the first audit: number-readback error rates are measured (round trip over 60,000 numbers, cross-language agreement over 10,000). Still English only.

*First audit text:* Coverage gaps are listed in the README (PDF in KOReader and foliate-js, cross-element marks in calibre). Conformance cases include non-ASCII text so offsets are checked beyond English. Only English fixtures exist; no right-to-left or CJK text yet. *Raise to 75:* add French, Spanish and a right-to-left chapter to the sample book.

## Recommendations
1. Add French, Spanish and right-to-left fixture chapters, matching the locales the accessibility skills support.
2. Pin GitHub Actions to commit SHAs.
3. When a model-backed (Kind 2) tool is added, re-audit under OWASP LLM01 (prompt injection from book text) and LLM05 (output handling).

**Next audit:** when the first real tool replaces probe-numbers, or at the next KOReader or calibre version pin.
