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

---

# Re-check: number-readback (2026-12-11)

**Content:** the read-back output itself (card, KOReader note, calibre text above numbers), `leaves/number-readback/README.md`, the updated main README, and the sample outputs.

## Dyslexia check

| Item | Result | Notes |
|---|---|---|
| Readability | Pass | Main README about grade 5 (Flesch-Kincaid estimate), tool README about grade 4; long sentences split |
| Web card typography | Pass | 18 px sans-serif (Atkinson Hyperlegible, then Verdana, Arial), letter spacing 0.02 em, dark text on off-white, left aligned |
| calibre read-back text | Pass after fix | Was 0.55 em (about 8 px, too small). Now 0.85 em sans-serif with taller lines |
| Card stays readable inside readers | Pass after fix | Readium CSS made the card see-through. Colours are now set inline, and the test checks the card's background |
| Picture of the result | Pass | README shows the KOReader note with alt text |

## Dyscalculia check

| Dimension | Result | Notes |
|---|---|---|
| 12 Number-to-word | Pass | This is what the tool does: every number gets words |
| 13 Chunking | Pass | Five or more ungrouped digits also get groups of three |
| 15 Cognitive processing | Pass | A permanent bypass, not a lesson: the read-back does the number work, the person only compares |
| Accuracy | Pass | 0 of 60,000 random numbers lost or changed a digit; the three languages agree |

**Adult number-handling items:**

| Item | Result | Notes |
|---|---|---|
| No recalled or retyped numeric codes | Pass | Codes are read digit by digit and grouped, so they can be checked without holding them in memory |
| Selection by name, not position | Pass | Tap the number itself; nothing asks you to pick "the item to the left" |
| Copy with read-back for numbers in columns | Pass | The tool is a read-back. The Ollama sample also prints the tool's exact lines after the model's answer, so numbers are never checked against a model's paraphrase |

**Result:** both gates pass.
