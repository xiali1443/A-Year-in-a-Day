# v0.2 Integrated visual acceptance / 整合版视觉验收

This is an independent design review of the actually rendered local Vite build, not a second concept image. Reviewed in a temporary loopback Chromium server (no external requests); evidence in `src/design/review-v02/`. The reference is the user's chosen 2.5D 18:00 river-window concept (`public/art/concept-sunset.png`). All pictured data is simulated; the Chinese note on the exported test card is a fabricated QA input, not the user's personal data.

## Actual review

| Viewport | 7 chapter screens | Horizontal overflow | Unhandled JS errors | Scene column visible during slider interaction |
| --- | --- | --- | --- | --- |
| 1440 × 900 | 7/7 | 0 | 0 | 764.2 px |
| 390 × 844 | 7/7 | 0 | 0 | 294 px |
| 320 × 700 | 7/7 | 0 | 0 | 249 px |

The initial-build measurements and original screenshots are in `src/design/review-v02/measurements.json`. The follow-up browser test independently confirmed the improved opening CTA at all three widths, including real clicks that advance to Chapter II. See `after-measurements.json`.

## Creative judgment

- **Reference fidelity:** The 18:00 pane retains the original sunset's warm curtain, trees, wood jamb, skyline, river bridge, illuminated boat, headphones, glass, and notebook. Dawn, noon, dusk, night preserve recognizable architecture and composition. No separate moodboard regeneration is warranted. On mobile, the shorter sticky timeline view crops some desk detail but retains the entire expressive river aperture, including light changes. The four captured states strongly convey one continuous place across a day.
- **Editorial rhythm:** Warm paper edge, generous breathing room, dark serif Chinese titles, small figure captions and lower-left time labels sustain a music album / printed booklet tone. The annual duration has a single large typographic focal point rather than a dashboard card grid. Desktop image and paper have balanced visual weights; narrow screens retain the same hierarchy in natural portrait flow.
- **Timeline:** Retain the selected linear scrubber and histogram. At 390 px and 320 px, the window and scrubber are visible together; the 320 × 700 previous/next button edges can fall just below the viewport, but the scrubber itself remains visible and the user may freely scroll. The timeline does not obscure the scene or overwrite natural light with decorative UI.
- **Postcard:** Native generation at all three widths returned 1080 × 1440; the follow-up actually downloaded the PNG. The warm matte paper, full scene aperture, compact music credit / note, and footer create a distinct print object. The supplied Chinese test note wraps to two lines and remains legible; it neither overlaps the scene nor the footer. Demo notice prominent at top. Evidence: `390-postcard-export-after.png`.

## Findings and fixes

| Finding | Status / design recommendation |
| --- | --- |
| Opening action originally fell below mobile fold | **Re-tested fixed.** Added over-scene "推开这扇窗" button ≥160 × 48 CSS px, y≈174 at 320 × 700 and y≈204 at 390 × 844. Desktop uses normal 454 × 53-ish paper action at y≈620. All three clicks reached Chapter II without error. |
| First desktop opening paper required extra scrolling | Spacing tightened in the frontend; desktop paper action visible on follow-up. Scrolling to footer/navigation is acceptable in an intentional chapter reading flow. |
| Closed curtain looks like rigid gray roller-metal folds | Scene agent notified; recommend warm woven matte cloth, organic asymmetric fold widths and softened highlights. Mobile shortened intro has thin sky/river seams where percentage-based curtain area differs from the source image's cropped aperture; use the same projected cover rectangle for both. This is a polish finding on the closed opening only, not a fault in the four open scene artworks. |
| Demo timeline said "实际数据时段" beside an explicit "模拟数据" badge | Frontend agent notified; use "模拟数据时段" in demo to remove contradiction, "实际数据时段" only in actual history, and design-time wording in collection mode. |
| Mobile postcards first screen shows only upper preview; actual print is strong | Intentional reading flow; preserve normal scrolling and save-button accessibility. No redesign recommended. |

## Evidence guide

- Original first build: `1440-intro.jpg`, `390-intro.jpg`, `320-intro.jpg`; updated `*-intro-after.jpg`.
- Annual report: `1440-report.jpg`, `390-report.jpg`, `320-report.jpg`.
- Time interaction: `390-timeline07.jpg`, `390-timeline12.jpg`, `390-timeline18.jpg`, `390-timeline22.jpg`; `320-timeline-slider.jpg`; `1440-timeline18.jpg`.
- Final print: `390-postcard-after-full.jpg` and actual `390-postcard-export-after.png`.
- The remainder documents all seven chapters and measured viewport states as independent reference evidence, not user-submitted content.

## Scope limitations

This visual pass uses Chromium at the stated desktop/mobile CSS viewport sizes, not a physical phone or Windows installation. It supplements independent behavioral/data/accessibility checks; it does not claim physical device, native font-rendering, screen-reader, performance or every possible imported song title/note test. The browser’s fonts were those installed in the cloud environment. Latest app-agent changes after the captured artifact may need targeted recapture. These are private project artifacts, not a public deployment.

**Visual conclusion:** Strong high-fidelity, recognizably same-place 2.5D execution, and a successful export design. The actual mobile first-action fix was verified; scene-opening curtain alignment and demo-vs-real wording are concrete remaining polish recommendations. Preserve the selected scene, typography and linear time interaction.

## Final freeze / closure

The last integrated fixes were independently rechecked on the packaged static build.

- Demo timeline now actually reads **模拟数据时段** in all three tested viewports. Captured browser headings in `final-measurements.json`; final opening actions still pass.
- Scene author replaced the metallic procedural shade with artwork of backlit warm linen, registered to the same source-image cover rectangle rather than the viewport. The first production build exposed a relative CSS asset-URL problem (solid fallback); correction resolves the asset against the document URL. Re-check of the corrected packaged build returned **HTTP 200** for `/art/window-curtain.webp` at 320, 390 and 1440, with no JS errors and all actual opening click transitions successful. The new `*-curtain-fixed.jpg` captures show a natural luminous fabric with no sky/river seams; `*-open-fixed.jpg` shows the resulting open artwork.
- `curtain-fixed-measurements.json` is the browser evidence. Both earlier polish findings are closed; no remaining visual blocker.

Design acceptance on these three Chromium viewports: **PASS**. This is still an independent rendered-visual judgment, not a claim of physical Windows or mobile device testing.
