# Independent QA plan / 一年，听成一天
Scope: original user plan and latest product contract. Five roles collaborate, QA does not change product implementation. Test cloud local prototype/build only; no user's PC, no deployment or personal data or external service access.

## Blocking gates
- G1: genre/visual original 2.5D cinematic scene: consistent window, composition, objects; four key day phases perceptible *without* numerical labels, transition continuous. Actual rendered screenshots required. No borrowed brand or commercial music/visual content.
- G2: full seven-chapter user path accessible, all core buttons/gesture/fallback keyboard; chapter navigation, audible and silent experience, slide/wrap 23↔0, explicit memory hour distinct from peak, no misrepresentation (including playlist coverage), postcard composed and saved PNG exactly 1080×1440.
- G3: truthful demo/personal identity and stats; import template CSV+JSON; validated invalid/duplicate IDs/cross-hour and cross-year clipping; fixed timezone explicit; same-title distinct track IDs; tied peaks; zero data. Playlist mode no fabricated times, explicit partial/unknown/over coverage, correct metadata-only reporting, no unsupported live retrieval or external requests. No actual personal data committed.
- G4: actual browser at 320,375,390,430 desktop, no horizontal overflow/clipping, no uncaught JS; load/error/empty; reduced motion; accessibility keyboard. Actual browser playback tests, global mute, rapidly scrub prevents stacked music; visibility pause. Record FPS/rendering caveats (cloud CPU and headless).
- G5: clean formal production build, no external account/payment/runtime dependencies; startup reproducible offline when assets installed, release docs/testing evidence accurate.

## Scoring (100)
Score with explicit evidence and deductions, no inflated hypothetical credit. 1.0 threshold total >=90, visual >=22/25, UX >=17/20, every hard gate satisfied.
| Category | Points | Evidence |
|---|---:|---|
| Visual quality |25| fixed-camera art/story cohesion (8), hierarchy/color/typography/layout (7), responsive detail (5), originality/no generic dashboard (5) |
| UX/interaction |20| full path/navigation (6), timeline pointer/touch/keyboard/snap/wrap (6), import/error/retry/blank states (4), memory and export affordance/clarity (4) |
| Motion/sound |15| meaningful continuous visual day progression (7), opt-in and sound lifecycle (5), motion reductions/perf behavior (3) |
| Creative/emotional |15| coherent "one year becomes a day" throughline (6), data anchored expressive copy (4), peak vs chosen memory distinction/postcard (5) |
| Features |10| sections complete, local import/templates, playlist fallback truthful (4), data presentation/controls (3), designed 1080×1440 download/share (3) |
| Data accuracy |5| independent fixtures exact stats and invalid/duplicates/ties (4), playlist metadata and provenance (1) |
| Performance/compatibility |5| tested viewport widths and no overflow (2), browser/frame probe and startup (2), no uncaught errors and accessible controls (1) |
| Engineering/docs |5| clean build and tests (2), clear docs/ownership/privacy/scope and design evidence (2), repeatability of tests (1) |

## Independent fixtures / oracle
`tests/qa/fixtures/listens-boundary.json` and CSV contain 4 in-year valid events, 1 out-of-year valid, 1 duplicate exact event, 3 invalid. At target 2025, UTC+8: 
- event qa-01 contributes 60 s to Jan 1 / hour 00 (starts 30 s before local year).
- qa-02 contributes 30 s to Dec 31 / hour 23 (ends 60 s outside year).
- qa-03 crosses Jan→Feb locally, 30 s before midnight, 60 after.
- qa-04 June 5, hour 23 contributes 60 s.
- Oracle: 240 s, 4 events, 5 local days, 3 distinct track IDs (two with same title), 2 artists, months Jan=90 Feb=60 Jun=60 Dec=30, hours 00=120 and 23=120 tie (all others 0). Fixture includes quoted comma/text and CRLF CSV.
- Out-of-year-only and malformed JSON: never show statistical annual peak where no duration, clear error or empty report.
- Playlist fixtures: 3 distinct IDs, 2 artists, 2 albums, 2 supplied durations totaling 300 s, duplicate and invalid ID. Expected count 5 => partial/missing 2, never automatic complete. Test unknown/over/complete counts and strict official URL parser rejecting malicious host/query. No actual playlist retrieval attempted, no network outside local app.

## Browser workflow
Start a controlled loopback server using production dist/ and independent local browser profile (scope loopback; intercept and block external requests). Record exact source snapshot, package lock/build logs, Chrome/headless version; screenshot each chapter/key scene at widths and inspect pixel-level actual rendering. Check overflow from DOM plus screenshot, not DOM alone. Use visible labels/interaction, independent import test data. For static SPA real behavior, download postcard and inspect PNG dimensions and content visually; no fabricated screenshot-based report. Data test separately run Vitest independent contract assertions. Capture console/pageerror messages, failed local responses, outward requests (should be none). If mobile FPS is headless simulation, state explicitly; not actual device claims. Verify actual UI evidence before release, do not equate declared implementation with pass.

## Findings format
Version/frozen source SHA, QA environment, reproducible steps and evidence, observed vs expected, priority P0 (block/security)/P1 (core correctness)/P2 (significant UX/reliability)/P3 (polish), owner and proposed fix, retest result and remaining gaps. If repeated failures, reassess design rather than retry unchanged. 
