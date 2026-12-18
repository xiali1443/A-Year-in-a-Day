# v1.1 independent acceptance: four dynamic palettes

Base: public v1.0 source ca606d6, existing QA independently passed 94/100. This iteration is a presentation change, not a redesign of statistics, scene content, import, or user data. QA scope is cloud-only built artifact, no personal PC, external posting or network sources.

## Approved visual references (read directly)
- 07:00 `1-清晨·雾蓝与米白.png`: soft blue/ivory surroundings and paper, slate navy headings, blue clock/accent and bars.
- 12:00 `2-午间·青玉与净白.png`: clean pale jade atmosphere and white paper, green/verdigris accents.
- 18:00 `3-黄昏·杏色与赤陶.png`: original apricot, amber, terracotta, warm paper and dark brown type.
- 22:00 `4-夜晚·靛蓝与暖金.png`: dark indigo shell and report panel, warm ivory foreground, gold current hour and selected chart bar, cool muted inactive bars.

All four references preserve the fixed cinematic scene and editorial layout. Aim for actual coherent palette coverage, not four independent isolated scenes or arbitrary CSS filters.

## Gates
1. Frozen production artifact independently built and hashed; prior 47 Vitest tests plus new theme tests, original 13-browser-scenario suite. No horizontal overflow, network requests (other than local), errors, new media/real audio source or statistics regression.
2. In actual browser, view 07/12/18/22 at desktop matching 1440×960 refs, plus phone 390×844 and narrow 320×720. Theme follows continuous time slider, interpolates intermediate states; 23→00 / 00→23 with no bright flash, hero/chart/focus/header all match theme. Compare layout rectangles within same chapter across hour changes, allowing intentional text reflow only. At least four visually distinct anchors. Test raw fractional scrub and keyboard changes, not only screenshot of static four states.
3. Compute foreground/background contrast of actual CSS for text, controls, field placeholders/labels, chart selection, native/custom focus, import dialog and calendar-empty/partial errors, night and every bridge between light/dark. Major text ideally ≥4.5:1 normal, ≥3:1 large. For gradient/alpha surfaces, report measured representative/limiting colors, not blanket WCAG certification. Transitions between opposite light/dark foregrounds must manage readable polarity rather than naïvely interpolate both through gray.
4. Under reduced motion preference and in-product toggle, do not animate theme changes. Preserve original scene/frame/audio settings and original synthesis only.
5. Choose memory hour independent from browsing and peak; actual downloaded PNG 1080×1440 palette follows that chosen hour (not browsing). Compare actual margins, art, time, chosen title/note/source across the four exports. Verify memory state survives back/forward and chart data is unchanged. No personal data loaded.

Review final screenshots and measured data with explicit findings and caveats. Physical device and cross-browser certification not claimed. Block only material failures; send fixable findings promptly to the relevant owner, then retest frozen artifact.
