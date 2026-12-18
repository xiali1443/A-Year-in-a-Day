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
