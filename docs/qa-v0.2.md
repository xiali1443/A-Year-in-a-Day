# Independent integrated acceptance — v0.2 candidate

**Disposition:** the first frozen integrated candidate passed its functional checks; recommend proceeding with the already identified entry UX improvement, truthful leap-year wording, and a fresh acceptance run before the 1.0 decision. This is an assessment of the original immutable production `dist` snapshot, not subsequent edits.

## Evidence and environment

- Separate cloud-local Chromium profile connected to an isolated loopback static server, external requests blocked and logged. No user PC, live music service, real accounts, real playlist content, or public deployment. Viewport emulation is not a physical iOS/Android/Windows test.
- Frozen artifact manifest and raw logs/screenshots: QA evidence directory `qa-music-v02-initial` (snapshot.sha256), additional same-build checks in `qa-music-v02-extra`, `qa-music-v02-touch`. These directories are independent evidence outside product source.
- Independent data contract tests: 12/12 PASS. Boundary fixture: 240 s / 4 events, 5 local days, 3 distinct tracks and 2 artists; January 90s, February 60s, June 60s, December 30s; hour 00 and 23 tie at 120s. Included duplicates, invalid entries, out-of-year event, quoted CSV and distinct same-title IDs. Verified against both file formats in actual browser.
- 12 distinct browser scenarios PASS (11 original plus empty/template check), with no uncaught JS, console error, local 4xx, blocked external request, or overflow finding. 320×720, 375×812, 390×844, 430×932 and 1440×900 each completed all seven chapters.

| Coverage | Independent measured result |
|---|---|
| Seven chapters | Demo source badge present, navigation, 23→00 / 00→23, keyboard wrap, genuine mouse slider, hour-button taps, memory back/restore and saved PNG pass. 320px actual CDP touch drag reached 23, snapped and updated clock; emulated touch only. |
| Timeline | 390px: scene 268.5px visible, range y678.6–710.6 within 844px viewport; desktop scene 733.7px visible, range y574.5–612.5. Seven different canvas hashes (actual 07, 10, 12, 16, 18, 20, 22); screenshots independently viewed. |
| Listening imports | JSON and CSV fixture exact oracle, malformed file shown as invalid, no-record hour explicit; peak tie 00:00/23:00, independent memory 12:00. Out-of-year-only valid import renders zero metrics and no peak, still exports. Four downloadable templates actually downloaded and parsed. |
| Playlist | Canonical link parse only; no request to external platform; explicitly states cannot retrieve songs. 3/5 partial, missing 2, blocks generation until consent; expected IDs A,B,X vs actual A,B,C same-count mismatch also blocks consent bypass. Known song catalog duration 5 minutes, explicitly not play history. Manually assigned track at 07:00 persists and unassigned 12:00 stays empty. |
| Postcard | Each download real PNG 1080×1440, not blank. Viewed actual demo 07, listening 12, collection 07 cards: matching art, chosen title/note, source marking; 40-grapheme limit, restored memory. No personal data in page share. |
| Sound | Before opt-in no context; after user click one running context; rapid 10-hour scrub one context, active/max 6 sources, 7 starts total; simulated visibility event suspended context and status showed paused, mute suspended; actual reduced-motion toggle stopped animation; prefers-reduced-motion honored at first load. |
| Performance | Both 390 and 1440px 2.0166s requestAnimationFrame stress timeline: 122 callback frames, ~60.0 FPS, p95 interval 16.7ms. 320px cold-load sample 132ms, 967,884 transferred bytes in 6 resource requests, scene decoded; these are local cloud-headless observations, not network/device benchmarks or actual audio listening. |

## Independent visual review

Actual chapter contact sheets and 7-hour scene progression reviewed, not just source declarations. Strongest decision is retaining one fixed camera and recognisable props, while the window relights coherently. Warm paper and terracotta numerals are distinctive; the narrative reads as a report rather than dashboard. Across desktop and mobile, morning, noon, dusk and midnight are unmistakable with labels hidden. Intermediate hours visibly blend. The compressed/sticky mobile timeline fixes the v0.1 concern: image stays visible as the slider is operated. Postcard is visually well framed and faithful to chosen hour, including a clearly marked demo report. The striped curtain looks more like a repeating blind than soft textile, less refined than the underlying art. Intro scene is too tall in this snapshot: 320px CTA y789.5–842.5, wholly below viewport; full 390px first chapter is ~1242px, and primary action requires scroll. This is not a navigation failure but materially weakens first impression. Some text in the narrow import modal is dense, though scrolling and controls remain usable.

## Priorities and ownership

- P2 Entry CTA outside first mobile viewport (actual 320px test above, also 390 screenshot). Frontend reported a 43svh intro and visible direct curtain action in newer build; retest newly frozen artifact. Do not treat newer claim as evidence here.
- P2 Timeline report copy hard-codes 365 days even for selected leap year. Prefer year-neutral copy. Frontend notified (source observation).
- P3 Closed curtain refinement; soften stripes/texture without delaying opening. Optional.
- Scope caveat: playlist flow is explicitly local metadata import plus link identification, not automated full NetEase retrieval. This is not tested with actual account/personal list.
- Performance/device caveat: measured cloud Chromium viewport, synthetic rAF/visibility event; physical devices and subjective audio listening unverified. No genuine user-study feedback.

## Provisional rubric (not final release verdict)

| Criterion | Score | Reason |
|---|---:|---|
| Visual quality | 22/25 | Coherent cinematic art and editorial type; early curtain less polished, intro fold and dense narrow controls |
| UX/interaction | 17/20 | Full path, robust timeline and consent; entry primary action below fold; dense scrolling import |
| Motion/sound | 13/15 | Visible transitions + measured lifecycle, no stacking, reduced motion; no physical-device or subjective audio evidence |
| Creative/emotional | 14/15 | Year-fold story and genuinely separate chosen memory; some generic chapter copy |
| Features | 10/10 | Complete in-scope seven-chapter, data, fallback, postcard, share |
| Data accuracy | 4/5 | Exact independent stats/IDs/ties, leap-year copy needs correction |
| Performance/compatibility | 4/5 | Measured isolated Chromium, all viewport checks; no real physical platforms |
| Engineering/docs | 4/5 | Build + repeatable independent tests, release documentation still in progress |
| **Total** | **88/100** | **Below 90 target; retest after P2 corrections and final documentation.** |

No fabricated user feedback or unsupported device claim. Final rubric and hard-gate decision require final frozen source/build, regression rerun and evidence.
