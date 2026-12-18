# Visual system • 一年，听成一天

Release design reference v0.1 · 2026-12-19 · Product design, no real user study claimed.

## 01 / Product promise

**One window; twenty-four hours; a moment that belongs to the listener.** We compress the calendar into a day only for actual timestamped listening history. A user can then select a moment to commemorate, which is deliberately independent of the statistically busiest hour. The window is a consistent place, not a succession of interchangeable illustration banners. The visual should invite the user to pause, not merely consume their numbers.

Three creative principles:
1. **The window is the place.** The composition, furniture, glass, headphones, desk and distant bridge stay in place. Dawn/noon/dusk/night change light and behavior, not architecture. A fixed point of view earns the metaphor of revisiting time.
2. **Paper carries the data.** Warm, quiet editorial typography and notebook-like separators complement the image. Only the highest-value number leads each scene. Keep graphs as visual notes, never dashboards.
3. **Memory belongs to the person.** Preserve a strict separation between facts, the collection-only report, and the personally chosen time. The postcard records a chosen moment, not a fabricated statistical claim.

## 02 / Visual exploration & user decision

Three original AI-generated references used comparable 18:00 riverfront scenes. The user explicitly chose direction 1.

| Direction | Library reference | Merits | Tradeoffs and decision |
|---|---|---|---|
| 1. Cinematic 2.5D illustration | `the selected cinematic concept reference`, `public/art/concept-sunset.png` | Strong atmospheric perspective and spatial separation, warm but restrained editorial treatment; feasible layered lighting, animated water and foreground motion | **Selected by user.** Match exact angle and prop placement across time states. Use layered still artwork, modest real-time effects and reduced-motion mode rather than claiming true 3D. |
| 2. Photoreal 3D | `the archived realistic 3D concept` | Convincing physical materials and architectural depth | More expensive to construct, optimally render and adapt on phones; overlaps familiar render aesthetic. Rejected by user's selection; not implemented. |
| 3. Watercolor / independent album | `the archived watercolor concept` | Distinct tactile grain, handmade feeling, strong still-print quality | Continuous interpolation risks visible wash/outline inconsistency; different artistic promise from chosen cinematic direction. Rejected by user's selection; not implemented. |

These references are visual concept images, not proof of current implementation; avoid claiming a real 3D renderer or an image-generated live scene. Keep scene imagery original, no music-service logo or copied branded annual-report UI.

## 03 / Palette & type

The canonical implementation values are in `src/design/tokens.css`. Semantic names (`--day-...`) can be used directly; short aliases (`--paper`, `--ink`, `--muted`, `--accent`, `--line`, `--serif`, `--sans`) exist for the Vue layout.

| Role | Value | Application |
|---|---|---|
| Paper | #F7F0E5 | Main editorial surface |
| Paper soft | #EFE5D6 | Natural grouping, only when functional |
| Paper bright | #FFFBF3 | High contrast field / selected paper |
| Ink | #292724 | Reading text, headers |
| Muted | #6C6259 | Provenance, captions, secondary copy |
| Burnt sienna | #9A492E | Primary action, actively selected value |
| Ochre light | #D9A065 | Non-text highlights and reflected light only |
| Sage | #496359 | Secondary functional status |
| Midnight | #191E23 / #253448 | Header dark areas, night scene |
| Hairline | #D7CAB9 | Delicate printed rules |

Avoid UI accents brighter than the river's reflection. Use strong color for current controls and source status only. Small text uses muted ink on paper, not low contrast ochre. On artwork, establish a predictable dark scrim or solid paper backing so the sunset or daytime sky cannot wash out labels.

Typography: Chinese serif display (Noto Serif CJK SC / Songti / STSong) for headlines and chosen-hour labels, high-readability native sans (Noto Sans CJK SC / PingFang / Microsoft YaHei) for explanatory copy and controls, Georgia or Times lining/tabular numerals. All fonts are local fallback; no network font loading/tracking. Avoid heavy bold on every line. Use editorial capital eyebrow, maximum two font families in a chapter, normal Chinese line break. Display 30–52px, hero 42–78px, major numeric 46–84px, body 15–16px / 1.65–1.8, 11–13px captions only where secondary. Titles can wrap; do not force small text to fit. Imported song/artist text can be arbitrarily long; wrap or ellipsis with a full-context accessible label.

## 04 / Composition and responsive states

**Desktop (≥900px):** one persistent full-height 4:5-ish window crop (56–60% width) beside a single warm-paper editorial sheet (40–44%). Limit text width to 520px. Header can be compact with chapter index and sound toggle. Do not place huge centered cards over the entire scene or expose dashboard-like panels. Asymmetrical editorial balance, fine rules separating data, generous breathing room. A cover takes the whole window or a dramatic split; supporting data moves on paper, image persists. Controls anchored where visual/interaction sequence expects them, not in a duplicated navigation bar.

**Mobile (<900px):** stacked scene window upper portion (~45–58 small-viewport units or 4:5 with modest crop), then one cohesive paper reading section. Reserve room for meaningful data controls, allow vertical scroll, no compulsory full-viewport fixed panel preventing content access. At 320px keep margins ≥18px, main controls ≥44px touch height, zero horizontal overflow; at 375/390/430px scene focus stays centered, controls fit width without two-row clutter. Buttons may stack if text is long. Respect bottom safe area. Intro cover can be full-height with deep legibility scrim, title and CTA separated from utilities; no white text directly on light sky. Do not obscure central window and river with decorative badges. At landscape short heights, allow normal scrolling and do not crop away action controls.

The scene is framed as a visual artwork and never stretched. Use `object-fit: cover` for crop, centered subject with modest `object-position` tuning based on actual screenshots. The scene asset aspect ratio from selected concept is 1122×1402 (roughly 4:5). The center river, bridge, and desk objects should remain recognizable across viewport widths. Image frame itself can carry no border on mobile; thin warm or dark border on desktop only. Preserve a subtle texture already in art, rather than adding artificial grain to the entire interface.

### UI grammar

- Primary buttons: rectangular with 3px radius, warm accent fill, clearly labeled (no icon-only critical action). Secondary bordered/text buttons. Standard OS local focus-visible ring.
- Separators: 1px subtle line; prefer typography and whitespace to shadows or card repetition. Optional lightly bordered album sleeve/print object is functional, not a UI card grid.
- Timeline: 24 bars or strokes scaled by actual listened seconds, selected bar warm accent, large 12-hour anchors and focused numeric label. A real slider supports touch, keyboard and screen reader input; prev/next have visible labels. 23→0 wraps for buttons and explicit controls; no inaccessible tiny target for individual 24 marks.
- In collection mode, do **not** present listening-time chart: the same timeline may function solely as a personal time chooser; label it as such. If user imports only a subset, source note stays visible and says coverage; unknown source total remains unknown.
- Metrics are readable text with units; use grouped data with separators rather than generic KPI cards. Zero events and ties need real messages. Demo label must stay visible at every statistics chapter. Error, partial and import instructions use plain actionable copy and not toast-only failure.
- Sounds begin off; a clear switch or button shows its state. Reduced-motion preference visible/useful. A simple chapter indicator and next/back controls have clear focus states. No automatic scroll trapping; preserve chosen time, input note, import state on back.
- Hover details are optional enhancements; any essential data works on touch. Tap/drag feedback responds immediately, settle using restrained 160–320ms transitions. Avoid decorative particles, glass clutter, heavy neon, preload audio, or continuous expensive full-canvas compositing on hidden tabs.

## 05 / Chapter-level layout

| Chapter | Visual / editorial order | Interaction |
|---|---|---|
| 1 推开这扇窗 | Product title in serif, short subtitle, warm image first. Source choices use two/three clear actions, not app-store badges. | Demo / own listening records / collection import; sound opt-in, skip intro. No fake fetch/loading success. |
| 2 有音乐的日子 / 我的收藏 | Primary headline count or duration depending on real data mode. Other totals and monthly listening blocks on printed-paper rhythm. | Actual data coverage and year/timezone/partial status, navigation and source adjustment. |
| 3 最常听歌的时刻 | Oversized tabular HH:00 with concise explanation, hour scene changes to true peak; show equal peaks when tied. | Collection uses selected time or meaningful top-artist collection metric, never claims playback timing. |
| 4 拨动时间 | Window is hero, small current hour, timeline below with height/selection and contextual song. | Scrub continuously; next/previous wrap; settle to nearest hour; absence of events explicit; selected report time must not unintentionally overwrite chosen memory. |
| 5 反复听过的歌 / 收藏的歌 | Sleeve-like typesetting, count labels and lightweight list, restrained separators. | Actual #1 track/artist with play count or collection song count. Scrollable details and no fake music preview. |
| 6 你想留下几点 | A new typographic pause and independent selection; note input echoes under title as personal caption. | Select memory hour (not inherently statistical peak) and actual track/collection information if supported. Note max 40 visible Unicode characters, counter; optional note can be empty. |
| 7 把这一刻带走 | Postcard art preview plus concise caption and source. | Generate and download actual PNG, restart or edit memory; if share link doesn't include personal data, state precisely what it shares. |

## 06 / Postcard print specification

Preferred canvas 1080×1440, parchment base #F7F0E5 and margin 54–72px. Title/English subtitle top left, large scene photo or inset (x~64 y~100 w952, h~970; use cover crop centered and clipped to inner rectangle); horizontal typographic separator below. Hour in large serif, 40-character optional note in readable 2–3 lines, actual song/artist if available, subtle source metadata. Scene image must reflect **chosen** memory hour; no claims that it was peak unless real data both supports and user selected it. Numeric data may be included only when appropriate to source, and partial/demo source indicators stay legible. Use native font fallback and measure wrapped text, do not truncate visible characters with half surrogate. Never use screenshot of entire webpage as postcard; canvas composes separate image and text. Include original art only; no service logos. In export, a deliberately designed still image is fine, animation remains in experience.

## 07 / Visual review gates

- Verify actual browser screenshots at 320/375/390/430 px and desktop (1440×900 target); inspect type sizing, image crop/relative contrast, chapter/action reachability, content and keyboard focus. A design spec alone is not a pass.
- Compare actual scenes against selected reference; aligned frame/props, distinct light and hue, no “jumping photograph” crossfade. Inspect scrub, repeated toggles, fast selection, static/reduced-motion variants.
- Data provenance visible, no invented playlist timing; real demo labels; no external network. Actual stats, explicit error and empty/partial states.
- Mobile interactions and safe areas; no horizontal overflow at 320px; touch targets and readable line length. Avoid stacking enough controls to create unreachable panels.
- Review the downloaded postcard at 1080×1440, meaningful text legible, correct hour, source and optional note; export success must be proven.
- User-selected visual style and original AI references are evidence of design decision, not user research or proof of product success. Remaining critique and actual evidence belong in the independent QA/revision docs.

## 08 / Time control alternatives — actual prototype review

`src/design/interaction-study.html` is a **separate exploratory prototype**, not the application entry point or live music data. Open directly from the source directory; the default is A, `?variant=dial` is B. Both use the same original sunset reference and explicitly labeled illustrative data, to compare information hierarchy, scale, and temporal controls without claiming live light or actual statistics.

| Study | Actual desktop | Actual phone | Decision |
|---|---|---|---|
| A. Linear 24-hour timeline | `src/design/study/linear-1440.jpg` | `src/design/study/linear-390.jpg` | **Recommend**. Adjacent bar heights are directly comparable, one slider maps continuously, horizontal phone gesture is straightforward, the entire input fits above the previous/next controls. |
| B. Circular clock dial | `src/design/study/dial-1440.jpg` | `src/design/study/dial-390.jpg` | A strong clock metaphor, but weight differences are less comparable radially and the control occupies vertical space on small phones. Avoid making the dial the primary scrub input. |

Chromium tests on the exploratory prototype: A at 320, 375, 390, 430 and 1440 px, B at 320, 390 and 1440 px; layout no horizontal overflow, range-input selection and previous/next 23→0→23 wrap verified. Visual screenshot inspection: the horizontal alternative leaves the art and title unobstructed, and the dark desk supports white cover lettering; the dial is attractive but extends the page by ~190 px on the 390px phone screen, with an additional redundant central hour label. This evidence confirms the design recommendation only, not full application acceptance. Final responsive shots should contain real product data/labels, not these sample values.
