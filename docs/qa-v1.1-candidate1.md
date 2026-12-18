# v1.1 first independent candidate — visual/function PASS; performance HOLD

Frozen exact static production artifact:
- JS `index-CQ1r5tdq.js` SHA256 `84935add690d6eff24b6eda78360ee0f84aaa46e6644e4094167ad608beb1a86`
- CSS `index-DWiMMlH8.css` SHA256 `491c51efba015f3d4bccb2de7a2f9fa24a4c69225657bc14d7e0909a1f20d8dc`
- HTML `index.html` SHA256 `e4be3af1a895f57b4e0e1a7adaee8a4962ea8d745ce780acd7dbab2eb494bd58`
- Complete QA manifest, logs, original screenshots and actual downloaded cards under independent `qa-v11-candidate1` evidence directory. Build independently produced byte-identical JS/CSS/HTML.

**Passed** 54/54 Vitest (47 previously plus seven theme tests), 13/13 legacy real Chromium cases + 5/5 new functional/visual theme cases. 93 actual screenshots, 13 actual PNG downloads. 0 JS/page/console errors, failed local responses, external requests, or document-width overflow. No real user PC, personal data, real service fetch or publication.

Actual screenshots were independently compared with all four Library-approved design images: correct mist-blue dawn, clean jade noon, apricot/terracotta dusk, indigo/gold night; fixed window composition, readable visual hierarchy and coherent full-shell/paper changes. Night/light bridge is a deliberately intermediate slate material with abrupt *contrast-safe text polarity switch* rather than simultaneous unreadable foreground/background crossfade. 118 actual DOM samples and 4011 foreground/background role comparisons across desktop/mobile, dark/other modals, focus, chart and cards: minima satisfy ≥4.5 text and ≥3 graphical/control. Actual 240 tenth-hour native range-input events: heading 4.50003, clock 4.50033, muted label 4.50016, shell ink 4.50022, active chart 3.00135 minimum ratio. Four actual transition intervals contain 28/12/30/39 distinct shell values and 28/15/28/39 paper values (intentional stable anchor holds). Scene frame top drift 0px. 23↔00 and reduced motion passed. These are sampled computed colors, not blanket WCAG certification.

Four actual memory-hour PNGs 1080×1440, selected track and note preserved across reselect: margin sampled RGB 07: (248,245,235), 12: (248,252,247), 18: (248,239,224), 22: (30,44,61), exactly matching chosen memory theme. Original browse hour 18 does not dictate the latter. Verified actual card content visually. Independent 2025 fixture in dark timeline has equal 00 and 23 bar heights 53px, all 22 intermediate hours zero height; no invented playback. Dark partial playlist preview/error explicitly requires user consent, local data only. No new music file or real recording asset in product.

## P1 release concern: desktop continuous slider performance

The legacy browser regression completed its functional assertions, but parallel desktop synthetic requestAnimationFrame workload gave only ~27.1 callback FPS. Isolated candidate desktop 3s native range-input stress: 21.10 callback FPS, p95 133.3ms; mobile same candidate 59.67 FPS, p95 16.7ms. To distinguish environment effects from product change, QA rebuilt read-only v1.0 commit ca606d6 in same cloud and verified exact original asset hashes; ran both sequentially with recording held and identical 1440×960 Chromium 158.0.8127.0 workload:

| Artifact | Callback FPS | p95 interval | Load |
|---|---:|---:|---:|
| exact v1.0 | 59.67 | 16.8ms | 152ms |
| v1.1 candidate1 | 19.89 | 149.9ms | 151ms |

Evidence: `qa-v11-base-perf/baseline/theme-results.json` and `candidate/theme-results.json`. This measures browser callback cadence during synthetic continuous scrubbing, not GPU presentation rate, physical device or ordinary clicking. Repeated candidate degradation vs matched baseline is real in this cloud test. Strong hypothesis is dynamic shell/paper background and inherited variable paint, not verified root cause yet. Frontend notified; actual video recording held. Prior visual/function decision should not be represented as full release approval. Recheck after performance mitigation. No visuals/statistics/API changes needed for other accepted requirements.

### Independent diagnostic
Transient QA-only style overrides in isolated browser, never product source:
- remove grain only: 21.20 FPS, p95 116.7ms
- freeze shell/paper gradients to flat colors only: 55.39 FPS, p95 33.2ms
- both: 60.00 FPS, p95 16.8ms

Evidence `qa-v11-base-perf/diagnostics/diagnostic-results.json`. This isolates dynamic gradient paint/invalidation as major contributor, grain a secondary overhead. Diagnostic flat backgrounds are **not acceptable visual fixes**. The mitigation must maintain actual rendered shell/paper colors and near-threshold contrast at bridge times. The independent harness now samples actual rendered screenshot pixels for anchor and bridge material/contrast validation, not tied to CSS background implementation. All candidate1 anchor and four bridge captures meet sampled pixel contrast; this is the comparison reference for remediation.
