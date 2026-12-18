# A Year in a Day • 一年，听成一天
Cloud-only persistent workspace. No external publication/account creation/paid API, no user PC, no credentials. No imitation of NetEase Cloud Music identity. User selected the original 2.5D cinematic sunset visual style. Development starts from the approved requirements document and the selected cinematic concept reference. See docs/CONTRACT.md.
Owner boundaries:
- visual: src/design/, docs/design-*.md, visual prototypes; coordinate CSS variables, typography, layout, UI review with frontend.
- frontend: package.json, package-lock, vite config, index.html, src/App.vue, src/main.ts, src/components/, src/style.css, front tests and docs/frontend*.md. Import artists' and data modules without editing them.
- scene: src/scene/, public/art/, docs/scene*.md. Own scene assets and audio, runtime component + postcard scene frame export.
- data: src/data/, docs/data*.md, data tests. Own robust data model and import.
- qa: tests/qa/, docs/qa*.md; independent test and review only, never alter product implementation. Parent coordinates integration, release documentation and version tags.
- parent: root docs/CONTRACT.md, README, version/release evidence, private coordination; no public publish unless separately approved.
All assets original or appropriately licensed; no raw personal playlist data included in release, no private API or blocked access bypass. Use persistent scratch not /tmp for source. Test source and build at each checkpoint.
