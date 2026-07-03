# Changelog

## 0.1.0 (2026-07-03)

Initial release.

- Scenario A (distill): finished .pptx → de-identified reusable template + design spec, registered into a local library. Validated end-to-end on a real 19-slide designer sales deck.
- Scenario B (generate): stored template + new content → audited, render-verified deck.
- `extract_spec.py`: usage-histogram palette/font extraction (handles designer decks whose theme1.xml is the stock Office theme).
- `audit.py`: hard color/font audit with `--whitelist-from-usage` mode.
- `logo_placeholder.py`, `lib_add.py`, `bootstrap_official.sh` (official Anthropic pptx toolchain fetched per-machine, never redistributed).
