#!/usr/bin/env python3
"""extract_spec2.py — usage-histogram design-spec extraction for designer decks.

v1 (extract_spec.py) read theme1.xml clrScheme — correct for decks built on a real
theme. Designer/export decks (Canva, Figma, agency) often carry the DEFAULT Office
theme while every real color is an explicit srgbClr on slide shapes. This version
harvests the palette from actual usage across slides and reports both channels so
you can see when the theme is a lie.

Usage: python3 extract_spec2.py deck.pptx [-o design-spec.md]
"""
import argparse, collections, re, sys, zipfile
from pathlib import Path


def harvest(pptx: Path):
    colors = collections.Counter()
    fonts = collections.Counter()
    scheme_refs = collections.Counter()
    slide_names = []
    theme_colors = {}
    theme_fonts = {}
    with zipfile.ZipFile(pptx) as z:
        for name in sorted(z.namelist()):
            if re.fullmatch(r'ppt/slides/slide\d+\.xml', name):
                slide_names.append(name)
                s = z.read(name).decode('utf-8', 'replace')
                colors.update(c.upper() for c in re.findall(r'srgbClr val="([0-9A-Fa-f]{6})"', s))
                fonts.update(re.findall(r'typeface="([^"]+)"', s))
                scheme_refs.update(re.findall(r'schemeClr val="(\w+)"', s))
        theme_name = next((n for n in z.namelist() if re.fullmatch(r'ppt/theme/theme1\.xml', n)), None)
        if theme_name:
            t = z.read(theme_name).decode('utf-8', 'replace')
            m = re.search(r'<a:clrScheme.*?</a:clrScheme>', t, re.S)
            if m:
                for slot, val in re.findall(r'<a:(\w+)>\s*<a:srgbClr val="([0-9A-Fa-f]{6})"', m.group(0)):
                    theme_colors[slot] = val.upper()
                for slot, val in re.findall(r'<a:(\w+)>\s*<a:sysClr[^/]*lastClr="([0-9A-Fa-f]{6})"', m.group(0)):
                    theme_colors[slot] = val.upper()
            for tag, slot in (('majorFont', 'major'), ('minorFont', 'minor')):
                m = re.search(r'<a:%s>\s*<a:latin typeface="([^"]*)"' % tag, t)
                if m:
                    theme_fonts[slot] = m.group(1)
    return colors, fonts, scheme_refs, theme_colors, theme_fonts, slide_names


OFFICE_DEFAULT = {'44546A', '4472C4', 'ED7D31', 'A5A5A5', 'FFC000', '5B9BD5', '70AD47', 'E7E6E6'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pptx', type=Path)
    ap.add_argument('-o', '--out', type=Path)
    args = ap.parse_args()

    colors, fonts, scheme_refs, theme_colors, theme_fonts, slides = harvest(args.pptx)

    theme_is_default = len(set(theme_colors.values()) & OFFICE_DEFAULT) >= 4
    lines = []
    lines.append(f'# Design Spec — {args.pptx.name}')
    lines.append('')
    lines.append(f'Slides scanned: {len(slides)}')
    lines.append('')
    lines.append('## Palette (usage-harvested whitelist)')
    lines.append('')
    lines.append('| Hex | Uses | Note |')
    lines.append('|-----|------|------|')
    for c, n in colors.most_common():
        note = ''
        if c in ('FFFFFF', 'FDFDFD'):
            note = 'white/near-white'
        elif int(c, 16) < 0x505050:
            note = 'dark/text family'
        lines.append(f'| #{c} | {n} | {note} |')
    lines.append('')
    lines.append(f'**Whitelist ({len(colors)} colors):** ' + ' '.join('#' + c for c in sorted(colors)))
    lines.append('')
    lines.append('## Theme channel (theme1.xml)')
    lines.append('')
    if theme_is_default:
        lines.append('⚠️ **theme1.xml is the STOCK OFFICE THEME — do not trust it.** All real design')
        lines.append('colors are explicit srgbClr values on slide shapes. Any element that falls back')
        lines.append('to theme colors (default table styles, unstyled charts) will render Office')
        lines.append('blue/orange and drift off-brand. Always set explicit colors from the whitelist.')
    else:
        lines.append('theme1.xml carries a real brand scheme; theme refs resolve on-brand.')
    lines.append('')
    lines.append('| Slot | Hex |')
    lines.append('|------|-----|')
    for slot, val in theme_colors.items():
        lines.append(f'| {slot} | #{val} |')
    lines.append('')
    if scheme_refs:
        lines.append('Theme references found in slide content (must stay on-brand or be replaced '
                     'with explicit whitelist colors): '
                     + ', '.join(f'{k}×{v}' for k, v in scheme_refs.most_common()))
        lines.append('')
    lines.append('## Fonts')
    lines.append('')
    lines.append(f"Theme fonts: major={theme_fonts.get('major', '?')} minor={theme_fonts.get('minor', '?')}"
                 + (' (stock defaults — ignore)' if theme_is_default else ''))
    lines.append('')
    lines.append('| Typeface | Runs | Role guess |')
    lines.append('|----------|------|-----------|')
    for f, n in fonts.most_common():
        role = ''
        if 'Black' in f or 'ExtraBold' in f or 'Bold' in f:
            role = 'display/headers'
        elif f in ('Calibri',):
            role = 'legacy default — likely NOT intentional'
        lines.append(f'| {f} | {n} | {role} |')
    lines.append('')
    lines.append('## Generation rules')
    lines.append('')
    lines.append('1. Generate by DUPLICATING existing template pages (add_slide.py), never from blank.')
    lines.append('2. Every explicit color must be in the whitelist above.')
    lines.append('3. No element may rely on theme fallback colors' + (' (theme is stock Office here).' if theme_is_default else '.'))
    lines.append('4. Replace {{Placeholder}} tokens only; never edit rPr/pPr/shape XML.')
    lines.append('5. Audit with audit.py against this template before delivery.')

    out = '\n'.join(lines) + '\n'
    if args.out:
        args.out.write_text(out)
        print(f'wrote {args.out}')
    else:
        sys.stdout.write(out)


if __name__ == '__main__':
    main()
