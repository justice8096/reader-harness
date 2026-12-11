# SAST/DAST Scan: reader-harness

**Date:** 2026-12-11
**Scope:** All tracked source: `tools/`, `probe/`, `web/adapter/`, `harness/*` (plugins, run scripts, Dockerfiles), `rh`, `compose.yaml`, `.github/workflows/`.
**Method:** Manual review against injection, path traversal, deserialization, secrets, ReDoS, unsafe rendering, network exposure and container hardening patterns, plus fault injection (see Testing).
**DAST:** Not applicable in the usual sense. There is no deployed service. The dev servers are local tools; their exposure is covered under F-1.

## Summary

| Severity | Found | Fixed | Accepted |
|---|---|---|---|
| Critical | 0 | 0 | 0 |
| High | 1 | 1 | 0 |
| Medium | 2 | 2 | 0 |
| Low | 4 | 1 | 3 |
| Info | 2 | 0 | 2 |

## Findings

### F-1 (High, fixed): dev views published on every interface with no password
- **CWE-306** Missing authentication for a critical function; **CWE-668** Exposure of resource to wrong sphere.
- **Where:** `compose.yaml` ports for the Vite dev servers (8701, 8702) and the noVNC views (8703, 8704).
- **Risk:** The noVNC views give full control of a GUI that can read and write the bind-mounted repo. The Vite dev server serves files under the repo root (`server.fs.allow`). Anyone on the LAN could reach them.
- **Fix:** Ports now bind to `127.0.0.1` unless `RH_BIND` is set. `RH_BIND=tailscale` resolves the machine's Tailscale address, so the opt-in stays on a private network. Documented in README and SECURITY.md.

### F-2 (Medium, fixed): vulnerable Vite in both web harnesses
- **CWE-22** Path traversal; `server.fs.deny` bypass (Vite 7.1.0 to 7.3.1, see npm advisories).
- **Fix:** Vite pinned to 7.3.8. `npm audit` reports 0 vulnerabilities in all three lockfiles.

### F-3 (Medium, fixed): unverified binary downloads in Dockerfiles
- **CWE-494** Download of code without integrity check.
- **Where:** KOReader AppImage, calibre installer script.
- **Fix:** KOReader AppImage checked against a pinned SHA-256. calibre now comes from the versioned `.txz` build, checked against a pinned SHA-256, in place of piping the installer script. `./rh pin` updates version and hash together so hashes are never copied by hand.

### F-4 (Low, fixed): KOReader plugin loaded code from an environment-controlled path only
- **CWE-427** Uncontrolled search path element.
- **Where:** `rhprobe.koplugin/main.lua` set `package.path` from `RH_ROOT` and failed to load on a real device.
- **Fix:** The plugin's own folder is searched first, then `RH_ROOT`. A missing tool now disables the plugin with a log line in place of a crash.

### F-5 (Low, accepted): containers run as root
- **CWE-250** Execution with unnecessary privileges.
- Files in `out/` and `baselines/` are root-owned on the host. The containers run only repo code and pinned upstream builds. Accepted for a local test bench; revisit if the harness ever runs untrusted books.

### F-6 (Low, accepted): GitHub Actions pinned by tag, not commit SHA
- **CWE-829** Inclusion of functionality from an untrusted control sphere.
- `actions/checkout@v4` and `actions/upload-artifact@v4`. The workflow has `contents: read` only and no secrets. Accepted; pin to SHAs if secrets are ever added.

### F-7 (Low, accepted): KOReader self-test reaches into `UIManager._window_stack`
- A private field, used to close first-run pop-ups before the screenshot. Only active with `RH_SELFTEST=1`. It may break on a KOReader upgrade; the test would then fail visibly, not silently.

### I-1 (Info): calibre transform parses untrusted EPUB content
- Parsing goes through calibre's own container API (lxml with calibre's safe settings). No custom XML parsing. Noted for when real-world books are used as fixtures.

### I-2 (Info): regex in probe tool
- `[0-9]+(?:[.,:][0-9]+)*` has no nested quantifier overlap; linear time. Not vulnerable to ReDoS (CWE-1333).

## Checked and clear
- No secrets, tokens or credentials in the repo or images.
- No `eval`, `innerHTML`, shell string building from untrusted input. The calibre run script passes paths as positional arguments to `bash -c`, not by string interpolation.
- The DOM adapter draws with the CSS Custom Highlight API and never changes the book's DOM.

## Testing that backs these results
- `./rh test`: all four readers pass, screenshots pixel-identical over three consecutive runs.
- `./rh selftest`: the checker fails all four readers when given a wrong answer key.
- Fault injection: probe offsets shifted by one character in all three languages; all four harnesses reported FAIL with the exact misplaced text.

---

# Re-audit: number-readback (2026-12-11)

**Scope:** `leaves/number-readback/` (Python, JavaScript, Lua), the read-back display code in `web/adapter/dom-adapter.mjs`, the KOReader and calibre adapter changes, `samples/`, and the new test tools.

| Severity | Found | Fixed | Accepted |
|---|---|---|---|
| Critical | 0 | 0 | 0 |
| High | 0 | 0 | 0 |
| Medium | 1 | 1 | 0 |
| Low | 2 | 1 | 1 |
| Info | 3 | 0 | 3 |

### F-8 (Medium, fixed): read-back silently dropped digits
- **CWE-682** Incorrect calculation; **CWE-1287** Improper validation of specified type of input.
- **Where:** early `read()` rules. `01:10` read as "one ten" and `040,717` as "forty thousand seven hundred seventeen": a leading zero vanished. For a tool people use to check numbers, a wrong read-back is a safety problem, not a cosmetic one.
- **Found by:** the round-trip property test (`tests/roundtrip.py`), before any port was written.
- **Fix:** a part that starts with zero is read digit by digit; times and thousands require no leading zero. Now 60,000 random numbers rebuild exactly (3 seeds), and all three languages agree on 10,000 more.

### F-9 (Low, fixed): calibre screenshot capture could save a wrong baseline
- **CWE-362** Race condition (timing of the first-run welcome page under load).
- **Fix:** the capture is checked and retried up to 5 times; `check.py` refuses to save a mostly-black baseline.

### F-10 (Low, accepted): read-back card uses a capturing click listener in the book document
- It only acts when the click lands inside a marked number, and then stops that click. Other taps reach the reader unchanged. Accepted.

### I-3 (Info): no injection path through labels
- Labels are built only from digits and a fixed word list. The web card sets `textContent`; calibre writes labels through lxml (escaped); KOReader stores them as plain note text.

### I-4 (Info): Ollama sample and model trust (OWASP LLM05, LLM09)
- The tool is pure: it takes text and returns words, with no file, shell or network access, so a prompt-injected tool call can do nothing harmful.
- A small model added its own "250,000" in a summary. The sample now prints the tool's exact read-backs after the model's answer, so numbers are checked against the tool, not the model.

### I-5 (Info): n8n sample carries a generated copy of the code
- `tools/build-samples.py --check` runs in CI so the copy cannot drift from the tested JavaScript port.
