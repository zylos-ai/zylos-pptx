#!/usr/bin/env bash
# Sparse-clone Anthropic's official skills repo (pptx toolchain) into the
# component data dir. The official scripts are NOT redistributed with this
# component (license: Anthropic all-rights-reserved, usage inside Claude
# services only) — each machine fetches its own copy from the public repo.
set -e
VENDOR="$HOME/zylos/components/ppt-template/vendor/anthropic-skills"
if [ -f "$VENDOR/skills/pptx/scripts/office/unpack.py" ]; then
  echo "official pptx toolchain already present: $VENDOR"
  exit 0
fi
mkdir -p "$(dirname "$VENDOR")"
rm -rf "$VENDOR"
git clone --depth 1 --filter=blob:none --sparse https://github.com/anthropics/skills "$VENDOR"
cd "$VENDOR"
git sparse-checkout set skills/pptx skills/brand-guidelines
echo "official pptx toolchain ready: $VENDOR/skills/pptx/scripts/"
