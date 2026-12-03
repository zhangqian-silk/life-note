---
name: web-verification
description: Verify web applications in a real browser with deterministic local-server lifecycle management, rendered-state assertions, console/network checks, and multi-viewport visual evidence.
---

# Web Verification

Verify web behavior against real rendered browser state rather than source inspection or mocked unit tests alone. Keep the user's repository as the current working directory.

## Tool Selection (Tool-Agnostic Priority)

Choose the best available browser driver in the current environment instead of hard-requiring a single CLI:
1. **Native agent browser tool or browser MCP** (e.g., built-in browser tool, Playwright MCP, Chrome DevTools MCP) when available.
2. **Project Playwright / Chromium runner** (e.g., `npx playwright`, existing e2e harness, or focused Playwright script).
3. **`browser-use` CLI** when installed and neither (1) nor (2) is available.

If no browser runtime is available, do not install external packages without authorization; report the missing capability clearly, complete independent static/unit checks, and distinguish source-based findings from real browser evidence.

## Local Server Lifecycle

When the app requires one or more local servers, resolve the absolute directory containing this `SKILL.md` into `SKILL_ROOT` and run the bundled server helper (cross-platform process-group isolation, port readiness wait, early-exit log excerpt, automatic teardown):

```bash
python3 "$SKILL_ROOT/scripts/with_server.py" --help
python3 "$SKILL_ROOT/scripts/with_server.py" \
  --server "npm run dev" --port 5173 \
  -- <verification command>
```

## Verification Procedure

1. **Inspect before acting:** load the target URL, wait for network/UI settle, and inspect the actual DOM or rendered screenshot rather than guessing selectors.
2. **Exercise the real user flow:** perform one logical action at a time, wait for navigation or state transition, and assert the resulting UI state, network response, or persisted data—never claim success from a click alone.
3. **Check runtime health:** capture and fail on unexpected `console.error`, uncaught `pageerror`, or failing application HTTP requests.
4. **Capture proportionate visual evidence:** for UI or layout changes, verify across **desktop and narrow/mobile widths**, and **light and dark themes** (plus keyboard navigation or zoomed/large text where relevant). Save temporary screenshots **outside the Git repository** (e.g., `/tmp` or scratch directory) so they never pollute commits.

## Safety & Honesty Boundaries

- Ask for user handoff before entering credentials, MFA, payment, publishing, or destructive external actions; clarify ambiguous authenticated accounts before acting.
- Clearly label verification scope: mock/fixture/loopback runs prove UI and integration wiring, not live production end-to-end behavior.

## Finish

Report the exact command and browser driver used, flows verified, console/network status, visual matrix covered, and any environment limitation.
