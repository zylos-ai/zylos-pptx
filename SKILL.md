---
name: ppt-template
version: 0.1.0
description: >-
  PPT template asset pipeline — distill a reusable brand template from a finished
  .pptx (strip business content to {{placeholders}}, keep all design), store it in
  a local template library, generate new on-brand decks from stored templates, and
  hard-audit color/font compliance. Use when: (1) user provides a finished deck to
  turn into a reusable template ("把这份PPT做成模板", "留存模板", "extract a template"),
  (2) user wants a new deck following a stored/company template ("按模板做PPT",
  "用XX模板生成", "make slides matching our template"), (3) user asks to audit a deck
  against brand colors/fonts, (4) any "PPT 跑色 / 配色不对 / 不像我们的模板 / 品牌不一致"
  complaint about generated slides.
type: capability

lifecycle:
  npm: false
  data_dir: ~/zylos/components/ppt-template
  hooks:
    post-install: hooks/post-install.js
    post-upgrade: hooks/post-upgrade.js
  preserve:
    - library/
    - config.json

upgrade:
  repo: zylos-ai/zylos-ppt-template
  branch: main

dependencies: []
---

# PPT Template

Two scenarios, one asset chain:

- **Scenario A — 建库 (distill, low-frequency)**: finished .pptx → de-identified
  `template.pptx` + `design-spec.md`, registered in the library.
  Full workflow: [references/distill.md](references/distill.md)
- **Scenario B — 用库 (generate, high-frequency)**: new content + stored template →
  new deck → audit → render QA. Full workflow: [references/generate.md](references/generate.md)

Routing: "把这份PPT做成模板/留存" → A. "按模板做一份PPT" → B; if the named template
is not in the library, run A first (ask for a source deck), then B.

## Foundations

The heavy lifting uses **Anthropic's official pptx toolchain** (OOXML unpack → edit
XML → clean → pack), fetched per-machine by `scripts/bootstrap_official.sh` into
`~/zylos/components/ppt-template/vendor/anthropic-skills/` — never vendored into
this repo (license: usage inside Claude services only; do not redistribute or fork
those scripts into standalone products).

Official scripts (at `vendor/anthropic-skills/skills/pptx/scripts/`):
`office/unpack.py`, `office/pack.py`, `clean.py`, `add_slide.py`, `thumbnail.py`.
Read `vendor/anthropic-skills/skills/pptx/editing.md` before heavy XML editing —
it documents formatting rules and pitfalls.

This component adds the asset layer the official skill lacks:

| Script | Purpose |
|--------|---------|
| `scripts/extract_spec.py` | Usage-histogram design-spec extraction (palette whitelist, fonts) |
| `scripts/audit.py` | Hard color/font audit vs a template (`--whitelist-from-usage` for designer decks) |
| `scripts/logo_placeholder.py` | Replace client-logo PNGs with same-size gray placeholder boxes |
| `scripts/lib_add.py` | Register a distilled template into the library |
| `scripts/bootstrap_official.sh` | Fetch official toolchain (idempotent) |

## Template library

```
~/zylos/components/ppt-template/library/<name>/
├── template.pptx    # distilled, de-identified template
├── design-spec.md   # palette whitelist, fonts, slot constraints
├── preview.jpg      # layout thumbnail grid (show this when picking layouts)
└── meta.json        # source, date, notes
```

List templates: `ls ~/zylos/components/ppt-template/library/`. Multiple templates
coexist; pick by name. `config.json` may set `default_template`.

## Non-negotiable rules

1. Generate by REUSING template pages (duplicate + fill placeholders), never from
   a blank deck — layout rebuilds drift.
2. Every deliverable passes `audit.py` (0 off-whitelist colors, 0 theme drift,
   fonts in spec) AND a LibreOffice render QA (audit can't see overflow).
3. Content must respect slot width constraints recorded in design-spec.md
   (e.g. big-number slots fit 3-4 chars). Shorter is safe, longer needs render QA.
4. Never trust theme1.xml blindly — designer decks carry the stock Office theme
   with all real colors explicit on shapes. `extract_spec.py` detects this.

## System dependencies

python3 + pillow + defusedxml, `libreoffice-impress`, `poppler-utils` (pdftoppm),
git. post-install checks these and prints install hints for missing ones.
