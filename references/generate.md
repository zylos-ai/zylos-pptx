# Scenario B — Generate a deck from a stored template

Input: content (outline, notes, data) + a library template name.
Output: audited, render-verified .pptx.

Set once per session:

```bash
DATA=~/zylos/components/ppt-template
OFF=$DATA/vendor/anthropic-skills/skills/pptx/scripts
TPL=$DATA/library/<name>
```

## 1. Plan slide mapping

Read `$TPL/design-spec.md` (whitelist, fonts, slot constraints) and view
`$TPL/preview.jpg`. Map each content section to a template page form. Vary layouts —
don't repeat the same text-heavy form for every slide.

## 2. Assemble structure

```bash
python3 $OFF/office/unpack.py $TPL/template.pptx work/
```

- Page used once: keep as-is.
- Page needed N times: duplicate BEFORE editing —
  `python3 $OFF/add_slide.py work/ slideK.xml` (never hand-copy slide files),
  then insert the printed `<p:sldId>` into `<p:sldIdLst>` at the right position.
- Unused pages: remove their `<p:sldId>` entries, then `python3 $OFF/clean.py work/`.
- **clean.py blind spot**: orphaned `ppt/comments/*.xml` from removed slides must be
  deleted manually (file + its `[Content_Types].xml` Override) or pack will fail.

## 3. Fill placeholders

Replace `{{tokens}}` with real content. Rules:

- Respect slot constraints from design-spec.md. Hero-number slots typically fit
  3-4 chars ("70+", "1K+", "85%"); plan-name slots 3-5 chars. Shorten content to
  fit the slot ("1,200+" → "1K+"), don't expect the slot to stretch.
- Longer-than-original text = overflow risk → must pass render QA (step 5).
- Fewer content items than template slots → delete the ENTIRE leftover group
  (shape + text + icon), not just its text.
- Escape `&` as `&amp;`; use XML entities for smart quotes.
- Verify no tokens remain: `grep -o '{{[^}]*}}' work/ppt/slides/*.xml` → expect
  only intentional leftovers (e.g. `{{Logo}}` images).
- Client/partner logo slots stay as gray `{{Logo}}` boxes unless the user supplies
  real images (drop-in replace the media file, keep the filename).

## 4. Pack + audit

```bash
python3 $OFF/office/pack.py work/ out.pptx --original $TPL/template.pptx
python3 ~/zylos/.claude/skills/ppt-template/scripts/audit.py out.pptx \
    --template $TPL/template.pptx --whitelist-from-usage --fonts <fonts from design-spec.md>
```

Required: OFF-WHITELIST explicit = 0, OFF-WHITELIST theme-resolved = 0,
OFF-SPEC fonts = none. Use `--whitelist-from-usage` when design-spec.md flags the
theme as stock Office (typical for designer decks); omit it only when the template
carries a real brand theme.

## 5. Render QA (mandatory)

The audit cannot see overflow, wrapping, or element collisions. Render and look:

```bash
soffice --headless --convert-to pdf --outdir . out.pptx
pdftoppm -jpeg -r 60 out.pdf qa    # then VIEW the qa-*.jpg images
```

Note: LibreOffice does not apply PowerPoint's autofit shrink, so text that
PowerPoint would squeeze shows as overflow here — treat it as a real defect and
shorten the content.

Fix → repack → re-audit → re-render until clean. Then deliver.
