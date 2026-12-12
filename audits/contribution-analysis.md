# Contribution Analysis Report
## reader-harness

**Report Date:** 2026-12-11
**Project Duration:** One session, 2026-12-11
**Contributors:** Justice (Human), Claude (AI Assistant)
**Deliverable:** Development and test harnesses for KOReader, Thorium Web, foliate-js and calibre, with a shared annotation format and a reference tool in three languages
**Audit Type:** Including remediation cycle

## Executive Summary

**Collaboration model:** Justice set the direction (a generic structure with small tools that run inside open-source readers) and chose among the options at each decision point. Claude researched each reader, designed the details, wrote and tested all the code, and ran the audits.

| Dimension | Justice / Claude |
|---|---|
| Architecture & Design | 40 / 60 |
| Code Generation | 0 / 100 |
| Security Auditing | 10 / 90 |
| Remediation Implementation | 0 / 100 |
| Testing & Validation | 5 / 95 |
| Documentation | 5 / 95 |
| Domain Knowledge | 45 / 55 |
| **Overall** | **15 / 85** |

## Attribution notes

- **Architecture (40/60).** Justice chose the four target readers, Docker on rogue, a separate repo, Thorium Web over Thorium Desktop, and which harness features to build. Claude designed the annotation format, the adapter for each reader, and the decision to make calibre's adapter write an annotated copy (its viewer has no plugin hook).
- **Domain knowledge (45/55).** Justice's own dyscalculia number-handling profile shaped concrete fixes: printing full dev addresses so no port has to be typed, `RH_BIND=tailscale` so no IP address has to be typed, and `./rh pin` so no hash is copied by hand. Claude supplied reader internals (KOReader crengine positions, Readium position lists, calibre's container API).
- **Testing (5/95).** Claude ran conformance, three full runs, a checker self-test and a fault-injection run. Justice has not yet reviewed the screenshots or run dev mode himself.

## Quality Assessment

| Criterion | Grade | Notes |
|---|---|---|
| Code Correctness | A- | All four harnesses pass; faults are caught in all four |
| Test Coverage | B+ | Strong on the happy path and on fault detection; PDF paths not built yet |
| Documentation | A- | Plain-language README checked against the dyslexia and dyscalculia gates |
| Production Readiness | B+ | Ready as a dev tool; dev views are deliberately unauthenticated and local-only |
| **Overall** | **A-** | |

## Remediation cycle

- **Found:** dev views open to the network (High), vulnerable Vite (Medium), unverified downloads (Medium), plugin search path (Low), plus seven npm advisories in the Thorium tree.
- **Directed by:** the project's standing gate rule (post-commit audit plus the two content gates), set by Justice.
- **Implemented by:** Claude.
- **Verified by:** rebuild of all images and a full `./rh test` and `./rh selftest` after the fixes.

## Key insight

Running the user's own accessibility gates on a developer tool changed the code, not only the docs. Three number-handling fixes became features of the command-line tool.


---

## Update: number-readback (2026-12-11)

Justice approved the plan to make number read-back the first real tool ("go for it"). The read-back rules were drawn from his own number profile (codes not recalled, digits transposed in columns). Claude designed the rules, wrote the three ports, the property and differential tests, the reader displays and the samples, found and fixed two digit-dropping bugs and one flaky capture, and ran all verification.

| Dimension | Justice / Claude |
|---|---|
| Architecture & Design | 30 / 70 |
| Code Generation | 0 / 100 |
| Testing & Validation | 0 / 100 |
| Domain Knowledge | 40 / 60 |
| **Overall for this change** | **10 / 90** |

Key insight: testing the tool against its own inverse (words back to digits) found real errors that hand-written cases had not.
