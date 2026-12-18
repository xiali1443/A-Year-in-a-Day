# Frontend implementation • 一年，听成一天

## Runtime
Vue 3 / TypeScript / Vite, no server or externally hosted UI dependency. npm ci; npm run dev; npm run build; npm run preview. Static `dist/` can be served using HTTP, including subdirectories; no claim of external publication. All scene/audio assets and user data logic stay local. Browser security may not allow directly opening a built file:// HTML; use localhost preview or a static HTTPS server.

## Seven chapters
1. Curtain, chosen cinematic window, explicit demo/record import, sound opt-in and skip.
2. Actual listening durations, days, tracks/artists, 12-month duration bars; collection profile instead of invented playback metrics.
3. Computed hour peak with ties and empty-state handling; collection artist summary instead of listening peak.
4. Continuous hour range, keyboard, hour marks, prev/next wrap; responsive compact sticky window on mobile so feedback stays visible while manipulating the timeline. Collection-mode user-chosen song assignments are not inferred play records.
5. Original disc illustration (CSS), per-track listening durations / counts / dates, artists; collection source order and count instead of playback rank.
6. Separate memory hour, song selection, grapheme-safe 40-character message; source provenance and calculated hour distinguished.
7. Draw a real PNG 1080×1440 from the same scene compositor, measured/wrapped text, user-triggered download, share page URL without user data, choose again or replay. Localhost links are clearly local previews, not a published product.

## UI state
Import uses native dialog; file upload and pasted data processed in memory only. Listening year + UTC offset are explicit. NetEase URL validation provides canonical ID context only, no automatic fetch; user-provided tracks and expected count/ID set determine coverage. Metadata contradictions, missing expected tracks, over-count, or unknown totals require explicit acceptance, not silent complete claim. No credentials solicited. Download templates from the data module. Invalid/duplicated records are disclosed.

The listening statistics, timeline and postcard separate calculated listening hour from independent user choice. Audio starts only after user interaction. Reduced motion is honored (system and in-app toggle), scene visibility and audio handling are scene-module responsibility.

## Selector contract for QA
`chapter` (data-step 0..6), `start-demo`, `open-import`, `import-dialog`, `mode-listening`, `mode-playlist`, `import-year`, `import-timezone`, `import-file`, `import-text`, `playlist-link`, `expected-count`, `accept-incomplete`, `confirm-import`, `import-preview`, `source-badge`, `total-duration`, `days`, `track-count`, `artist-count`, `playlist-track-count`, `playlist-coverage`, `peak-hour`, `current-hour`, `timeline-range`, `prev-hour`, `next-hour`, `hour-N`, `memory-range`, `memory-note`, `memory-count`, `memory-hour`, `generate-postcard`, `save-postcard`, `postcard-image`, `sound-toggle`, `motion-toggle`, `nav-next`, `nav-prev`.

## v1.1 — clock-linked material system

The app now uses one active **displayed scene hour**, `sceneHour`, for both the existing
window scene and the complete material palette. `src/frontend/theme.ts` uses the
scene's shared smoothstep blend (not a second timer or nearest-hour class). The
four authored anchor palettes are the approved 07:00 mist blue/cream,
12:00 jade/white, 18:00 apricot/terracotta, and 22:00 indigo/gold mockups.
The shell gradient, paper gradient, typography, data chart, focus, inputs, navigation,
modal, shadows and disc label follow the same hour. No dimensions or positioning
depend on the theme. Scene art and its fixed image-local caption scrim are not
recolored. Input and modal `color-scheme` follow their actual material polarity.

At the night/day inversion, continuous simultaneous foreground/background
interpolation would necessarily violate readable contrast. The colors of the
base materials interpolate with the scene; a contrast guard chooses the accessible
ink polarity and minimally corrects outlying gradient endpoints and ink/accent
roles when necessary. The polarity flips atomically (no intermediate CSS tween).
Chart and interactive boundary colors maintain at least 3:1, normal text and
primary button labels at least 4.5:1 against their material endpoints.
The reduced-motion setting retains the instantaneous accessible theme while
suppressing the existing scene/transition animation.

Postcard generation still draws the 1080×1440 scene composition and existing
content geometry into a real canvas. The canvas material and text palette is
resolved from its own `PostcardContent.hour`, supplied from the **selected memory
hour**; it never uses a stale browse hour, peak or arbitrary CSS state.
All theme logic is local and deterministic; no new dependency, remote API or
accounting/data changes.

Validation: `tests/frontend/theme.test.ts` checks the four anchor materials,
fractional and 24-hour wrap, and AA text/3:1 focus-and-component contrasts over
2,400 centi-hour samples. Actual Chromium production build at 1440×900,
390×844 and 320×568 verified the four authored colors, identical frame geometry
across hours, dark native import dialog, 23→00 wrap, separate 07:00/22:00 postcard
PNG exports (1080×1440, sampled light/dark material pixels), no horizontal overflow,
page errors or HTTP failures. No physical Windows device was accessed for v1.1;
these checks are cloud-browser checks of the responsive web application.

### Performance checkpoint (v1.1 candidate review)

Independent 1440×960, three-second synthetic range-scrub comparator found
v1.0 **59.67 FPS / p95 16.8 ms**, initial v1.1 **19.89 FPS / p95 149.9 ms**.
Controlled CSS overrides isolated the expensive full-viewport CSS gradient
raster, not the palette guard: removing grain alone 21.20 FPS; fixing the
gradient colors 55.39 FPS; both diagnostic overrides 60.00 FPS. Those flat
diagnostic overrides were **not** shipped.

The shell and sheet now draw the precise, contrast-guarded gradient endpoints
to a bounded 256px material-only canvas (matching CSS 135-degree geometry and
the original farthest-corner radial shapes, with compositor scaling).
Nothing is flattened or rounded to palette anchors; actual foreground colors,
theme hours, chart, postcard geometry and original grain remain intact.
This reduces gradient computation from millions of viewport pixels to at most
65,536 material pixels per surface, and the grain is isolated in its own
compositor layer. Solid matching fallback backgrounds prevent blank surfaces
before a canvas is available. Canvas layers are decorative and paint-only.

Same production browser comparator after the fix: desktop **58.01 FPS /
p95 16.8 ms**, mobile **56.35 FPS / p95 16.8 ms**; independent QA retests the
actual rendered colors and regressions before release.
