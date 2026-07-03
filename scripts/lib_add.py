#!/usr/bin/env python3
"""Register a distilled template into the local template library.

Usage: python3 lib_add.py <template.pptx> <design-spec.md> <name> [--source "..."] [--notes "..."]

Creates ~/zylos/components/ppt-template/library/<name>/ with template.pptx,
design-spec.md, preview.jpg (rendered via the official thumbnail.py) and meta.json.
"""
import argparse, datetime, json, shutil, subprocess, sys
from pathlib import Path

DATA = Path.home() / 'zylos/components/ppt-template'
LIB = DATA / 'library'
THUMB = DATA / 'vendor/anthropic-skills/skills/pptx/scripts/thumbnail.py'

ap = argparse.ArgumentParser()
ap.add_argument('pptx'); ap.add_argument('spec'); ap.add_argument('name')
ap.add_argument('--source', default=''); ap.add_argument('--notes', default='')
a = ap.parse_args()

dest = LIB / a.name
if dest.exists():
    sys.exit(f'ERROR: template "{a.name}" already exists at {dest}')
dest.mkdir(parents=True)
shutil.copy(a.pptx, dest / 'template.pptx')
shutil.copy(a.spec, dest / 'design-spec.md')
if THUMB.exists():
    subprocess.run([sys.executable, str(THUMB), str(dest / 'template.pptx'),
                    str(dest / 'preview'), '--cols', '4'], check=True, cwd=THUMB.parent)
    p = dest / 'preview.jpg'
    if not p.exists():
        for c in sorted(dest.glob('preview*.jpg')):
            c.rename(p); break
else:
    print(f'WARN: {THUMB} missing — run scripts/bootstrap_official.sh first; no preview generated')
meta = {'name': a.name, 'source': a.source, 'notes': a.notes,
        'created': datetime.date.today().isoformat()}
(dest / 'meta.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False))
print(f'Registered template "{a.name}" at {dest}')
