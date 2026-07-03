# Scenario A — Distill a template from a finished deck

Input: a finished .pptx (usually WITH business content — customers rarely have a
clean .potx). Output: a library entry (`template.pptx` + `design-spec.md` +
`preview.jpg` + `meta.json`).

Set once per session:

```bash
DATA=~/zylos/components/ppt-template
OFF=$DATA/vendor/anthropic-skills/skills/pptx/scripts
bash ~/zylos/.claude/skills/ppt-template/scripts/bootstrap_official.sh  # idempotent
```

## 1. Survey

```bash
python3 $OFF/thumbnail.py deck.pptx overview --cols 4
```

Read `overview.jpg` (it is an image — view it). Identify distinct **layout forms**
(cover, stat tiles, card grids, case-study pattern, comparison table, pricing,
closing…). Note which slides are duplicates of the same form.

Also check where the design lives:

```bash
python3 -c "from pptx import Presentation; p=Presentation('deck.pptx'); print(len(p.slides),'slides,',len(p.slide_masters[0].slide_layouts),'layouts')"
```

1 master / 1 layout = designer/export deck (Canva, Figma, agency): all design is
drawn per-slide, theme is meaningless, and cloning representative pages is the ONLY
faithful path.

## 2. Prune to representative pages

Keep ONE page per layout form; drop duplicates and one-off bespoke pages unless the
user wants them. Then:

```bash
python3 $OFF/office/unpack.py deck.pptx unpacked/
# remove dropped slides' <p:sldId> entries from ppt/presentation.xml <p:sldIdLst>
# (rId mapping is in ppt/_rels/presentation.xml.rels)
python3 $OFF/clean.py unpacked/
```

**clean.py blind spot**: it does NOT remove orphaned `ppt/comments/*.xml` from
deleted slides — pack validation will fail with "Unreferenced file". Fix manually:
delete the file AND its `<Override>` in `[Content_Types].xml`.

## 3. De-identify text

Replace business content inside `<a:t>` runs with `{{Placeholder}}` tokens.
Parallel subagents (one per slide group) work well — give each these rules:

- REPLACE: client names, numbers/metrics, claims, case details, product specifics.
- KEEP: the owner's own brand marks, generic structural headers ("Company
  Overview"), design glyphs ("01"/"02", "BEFORE"/"AFTER"), empty runs.
- Touch ONLY text inside `<a:t>` — never attributes, `<a:rPr>`, geometry, tables.
- Sentence split across runs → placeholder into the first run, empty the rest.
- Tokens must be role-descriptive and numbered: `{{Feature 1 title}}`.
- **Big-font slots (hero numbers, plan names) need SHORT tokens** (`{{M1}}`, not
  `{{Metric 1 value}}`) or the template itself overflows.
- Placeholder length ≤ original length.

## 4. De-identify images

Client logos / business photos must go; design elements stay (decorative shapes,
card backgrounds, the owner's own logo, illustrations).

- Build a labeled contact sheet of the images referenced by kept slides and view
  it. Images that look blank on white may be white-on-transparent design elements —
  re-render suspicious ones on a dark background before judging.
- Check cross-slide sharing (same media file used by multiple slides) before
  replacing.
- Replace: `python3 scripts/logo_placeholder.py ppt/media/imageNN.png ...`
  (overwrites in place, same pixel size, geometry unaffected).

## 5. Pack, spec, verify

```bash
python3 $OFF/office/pack.py unpacked/ template.pptx --original deck.pptx
python3 ~/zylos/.claude/skills/ppt-template/scripts/extract_spec.py template.pptx -o design-spec.md
python3 $OFF/thumbnail.py template.pptx template-overview --cols 4
```

View the thumbnail: placeholders visible, design intact, no leaked content, no
overflowing tokens. If a token wraps in a slot, shorten it (step 3 rule) and repack.

Record slot-width constraints discovered here into design-spec.md by hand (e.g.
"metric value slots: ≤4 chars; plan names: 3-5 chars like Air/Pro/Ultra").

## 6. Register

```bash
python3 ~/zylos/.claude/skills/ppt-template/scripts/lib_add.py template.pptx design-spec.md <name> --source "original.pptx" --notes "..."
```
