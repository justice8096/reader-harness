# Content accessibility checks: reader-harness

**Date:** 2026-12-11
**Content:** `README.md`, `SECURITY.md`, and the messages `./rh` prints
**Gates:** dyslexia-support-skill content-accessibility-check (locale us); dyscalculia-support-skill content-accessibility-check (format tool, audience post-secondary, depth standard)

## Dyslexia check

| Domain | Result | Notes |
|---|---|---|
| Typography & layout | N/A | Rendered by GitHub; the repo does not control font or spacing |
| Content structure | Pass | Reading grade about 6 (Flesch-Kincaid estimate); about 13 words per sentence; no paragraph over 4 sentences; numbered steps; clear headings |
| Navigation | Pass | Headings by task (Running it, Screenshots, Moving to a new release) |
| Media & alternatives | Pass after fix | Added a screenshot of a passing run, with alt text |

**Fixed:**
1. One long sentence about `RH_BIND` split into short steps with a code block.
2. "Marks" and "annotations" were both used. The README now says once that the code calls marks annotations, and uses "marks" after that.
3. No picture of the result. Added the KOReader screenshot with a text description.

## Dyscalculia check (dimensions that apply to a developer document)

| Dimension | Before | After | Notes |
|---|---|---|---|
| 5 Visual clarity | 2 | 3 | Ports moved from running text to a labelled list |
| 6 Accommodations | 2 | 3 | Commands print the exact address to open |
| 12 Number-to-word | 1 | 3 | Thresholds and times given in words ("two days", "5 in every 1,000 pixels") |
| 13 Rounding | 1 | 3 | Output no longer shows `0.0000%`; it says "no pixels changed" or "about 3 in 1,000 pixels" |
| 14 Percentages | 1 | 3 | Percentages replaced by natural frequencies |
| 15 Cognitive processing | 1 | 3 | Number tasks removed, not just explained (see below) |

The instructional dimensions (CRA, number sense, manipulatives, multisensory, math anxiety, progress monitoring) do not apply to a developer README.

**Adult number-handling items:**

| Item | Before | After |
|---|---|---|
| No recalled or retyped numeric codes | Fail: dev mode printed `http://<this host>:8703`; README asked for an IP address | Pass: `./rh dev` prints the full address; `RH_BIND=tailscale` fills in the IP |
| Selection by name, not position | Pass | Pass: every command takes a reader name |
| Copy with read-back for numbers in columns | Fail: updating KOReader or calibre meant copying a 64-character hash | Pass: `./rh pin` downloads, hashes and writes it, and prints the hash in groups of 8 for comparison |

**Result:** both gates pass.
