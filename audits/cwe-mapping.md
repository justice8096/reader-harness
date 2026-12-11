# CWE Mapping: reader-harness

**Date:** 2026-12-11

| Finding | CWE | Status | OWASP Top 10 2021 | OWASP LLM Top 10 2025 | NIST SP 800-53 | ISO 27001:2022 | SOC 2 | MITRE ATT&CK |
|---|---|---|---|---|---|---|---|---|
| F-1 dev views exposed, no password | CWE-306, CWE-668 | Fixed | A01, A07 | n/a | AC-3, SC-7 | A.8.20 | CC6.1, CC6.6 | T1133 External Remote Services |
| F-2 vulnerable Vite | CWE-22 | Fixed | A06 | LLM03 Supply Chain | SI-2, RA-5 | A.8.8 | CC7.1 | T1190 |
| F-3 unverified downloads | CWE-494 | Fixed | A08 | LLM03 Supply Chain | SI-7, SR-4 | A.8.19 | CC7.1 | T1195.002 |
| F-4 search path from env | CWE-427 | Fixed | A08 | n/a | CM-7 | A.8.19 | CC8.1 | T1574 |
| F-5 containers as root | CWE-250 | Accepted | A05 | n/a | AC-6 | A.8.2 | CC6.3 | T1611 |
| F-6 actions pinned by tag | CWE-829 | Accepted | A08 | LLM03 Supply Chain | SR-3 | A.5.21 | CC9.2 | T1195.001 |
| F-7 private KOReader field | CWE-1104 (unmaintained interface use) | Accepted | A06 | n/a | SA-22 | A.8.28 | CC8.1 | n/a |
| I-2 regex reviewed | CWE-1333 | Not vulnerable | n/a | n/a | SI-10 | A.8.28 | n/a | n/a |
| F-8 read-back dropped digits | CWE-682, CWE-1287 | Fixed | A04 | LLM09 Misinformation | SI-10 | A.8.28 | PI1.2 | n/a |
| F-9 baseline capture race | CWE-362 | Fixed | A04 | n/a | SI-10 | A.8.29 | CC8.1 | n/a |
| F-10 capturing click listener | CWE-1021 (UI layer) | Accepted | A04 | n/a | SC-18 | A.8.28 | n/a | n/a |

**EU AI Act Art. 25:** not applicable as a provider obligation. reader-harness contains no AI model; tools that use a local model will be audited when they are added.

**MITRE ATLAS:** no machine-learning components in this release.

## Aggregate

- Mapped CWEs: 12 (after the number-readback re-audit)
- Fixed: 6. Accepted with reason: 4. Not vulnerable: 1.
- No open Critical or High findings.

## Re-audit: French, Spanish and PDF (2026-12-11)

| CWE | Where | Status | OWASP | NIST SSDF |
|---|---|---|---|---|
| CWE-407 Inefficient algorithmic complexity | Lua port: character offsets recounted from the start for each number | Fixed; guarded by tests/speed.py in CI | A04 Insecure Design | PW.7, PW.8 |
