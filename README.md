# zylos-ppt-template

PPT template asset pipeline for Zylos agents: distill reusable brand templates from
finished decks, keep them in a local library, generate new on-brand decks from them,
and hard-audit color/font compliance.

Built on top of Anthropic's official pptx toolchain (OOXML unpack → edit → pack),
which is fetched per-machine from the public `anthropics/skills` repo at install
time — not redistributed here.

## Install

```bash
zylos add ppt-template
```

## What it adds over the official pptx skill

The official skill is single-session construction machinery. This component adds the
asset layer: template distillation (de-identification of content while preserving
design), a persistent multi-template library, programmatic design-spec extraction,
and a hard color/font audit gate plus render QA loop.

See SKILL.md for the workflows.
