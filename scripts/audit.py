#!/usr/bin/env python3
"""Reusable brand-compliance audit for .pptx decks.

Scans every slide/chart/drawing XML part for:
  - explicit colors  (<a:srgbClr val="...">)
  - theme color refs (<a:schemeClr val="...">), resolved against the deck's
    own theme1.xml clrScheme (honoring the master's clrMap for tx1/bg1 etc.)
  - fonts (typeface="...") explicit in content, plus theme major/minor fonts

Compares against a whitelist extracted from a reference template (its theme
clrScheme) and reports off-whitelist offenders.

Usage:
  python3 audit.py deck.pptx [deck2.pptx ...] --template template.pptx
"""
import argparse
import re
import sys
import zipfile
from collections import Counter

CLR_SCHEME_RE = re.compile(r"<a:clrScheme.*?</a:clrScheme>", re.S)
ROLE_RE = re.compile(
    r"<a:(dk1|lt1|dk2|lt2|accent[1-6]|hlink|folHlink)>\s*"
    r"<a:(?:srgbClr val|sysClr[^/>]*?lastClr)=\"([0-9A-Fa-f]{6})\""
)
SRGB_RE = re.compile(r'<a:srgbClr val="([0-9A-Fa-f]{6})"')
SCHEME_RE = re.compile(r'<a:schemeClr val="(\w+)"')
FONT_RE = re.compile(r'typeface="([^"+][^"]*)"')  # skip +mj-lt / +mn-lt refs


def theme_scheme(z):
    """role -> hex from the deck's own theme1.xml."""
    names = [n for n in z.namelist() if re.match(r"ppt/theme/theme\d+\.xml", n)]
    scheme = {}
    for n in sorted(names):
        xml = z.read(n).decode(errors="replace")
        seg = CLR_SCHEME_RE.search(xml)
        if seg:
            for role, hx in ROLE_RE.findall(seg.group(0)):
                scheme.setdefault(role, hx.upper())
    return scheme


def theme_fonts(z):
    xml = z.read(sorted(n for n in z.namelist()
                        if re.match(r"ppt/theme/theme\d+\.xml", n))[0]).decode(errors="replace")
    out = {}
    for which in ("majorFont", "minorFont"):
        seg = xml.split(which, 1)
        if len(seg) > 1:
            m = re.search(r'latin typeface="([^"]*)"', seg[1])
            out[which] = m.group(1) if m else "?"
    return out


def clr_map(z):
    """master clrMap: tx1->dk1 etc."""
    mapping = {"tx1": "dk1", "bg1": "lt1", "tx2": "dk2", "bg2": "lt2"}
    for n in z.namelist():
        if re.match(r"ppt/slideMasters/slideMaster\d+\.xml", n):
            m = re.search(r"<p:clrMap ([^/]+)/>", z.read(n).decode(errors="replace"))
            if m:
                for attr in re.finditer(r'(\w+)="(\w+)"', m.group(1)):
                    mapping[attr.group(1)] = attr.group(2)
    return mapping


def content_parts(z):
    return [n for n in z.namelist() if re.match(
        r"ppt/(slides/slide\d+\.xml|charts/chart\d+\.xml|drawings/drawing\d+\.xml)", n)]


def audit_deck(path, whitelist, spec_fonts=None):
    z = zipfile.ZipFile(path)
    scheme = theme_scheme(z)
    cmap = clr_map(z)
    explicit = Counter()
    scheme_refs = Counter()
    fonts = Counter()
    for part in content_parts(z):
        xml = z.read(part).decode(errors="replace")
        for hx in SRGB_RE.findall(xml):
            explicit[hx.upper()] += 1
        for ref in SCHEME_RE.findall(xml):
            scheme_refs[ref] += 1
        for f in FONT_RE.findall(xml):
            fonts[f] += 1

    def resolve(ref):
        role = cmap.get(ref, ref)
        if role in ("phClr",):
            return None
        return scheme.get(role)

    resolved = {}
    for ref in scheme_refs:
        resolved[ref] = resolve(ref)

    wl = {c.upper() for c in whitelist}
    off_explicit = sorted(c for c in explicit if c not in wl)
    off_theme = sorted(f"{ref}->{hx}" for ref, hx in resolved.items()
                       if hx and hx not in wl)

    print(f"\n=== {path} ===")
    print(f"deck theme clrScheme: { {k: scheme[k] for k in sorted(scheme)} }")
    print(f"distinct EXPLICIT colors in content: {len(explicit)}")
    print(f"  all: {', '.join('#'+c for c in sorted(explicit))}")
    print(f"OFF-WHITELIST explicit: {len(off_explicit)}")
    if off_explicit:
        print(f"  offenders: {', '.join('#'+c for c in off_explicit)}")
    print(f"theme refs used in content: {dict(scheme_refs) or '{}'}")
    print(f"OFF-WHITELIST theme-resolved: {len(off_theme)}"
          + (f"  ({', '.join(off_theme)})" if off_theme else ""))
    tf = theme_fonts(z)
    print(f"theme fonts: major={tf.get('majorFont')} minor={tf.get('minorFont')}")
    print(f"explicit fonts in content: {sorted(fonts) or '(none — inherit theme)'}")
    if spec_fonts:
        bad = [f for f in fonts if f not in spec_fonts]
        badt = [v for v in tf.values() if v not in spec_fonts]
        print(f"OFF-SPEC fonts: {sorted(set(bad + badt)) or 'none'}")
    return {
        "deck": path,
        "distinct_explicit": len(explicit),
        "off_whitelist_explicit": len(off_explicit),
        "offenders": off_explicit,
        "off_theme": off_theme,
        "explicit_fonts": sorted(fonts),
        "theme_fonts": tf,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("decks", nargs="+")
    ap.add_argument("--template", required=True)
    ap.add_argument("--fonts", nargs="*", default=None,
                    help="allowed font typefaces (default: template theme fonts)")
    ap.add_argument("--whitelist-from-usage", action="store_true",
                    help="harvest whitelist from template slides' explicit srgbClr "
                         "usage instead of theme clrScheme (for designer decks whose "
                         "theme1.xml is the stock Office theme)")
    args = ap.parse_args()

    tz = zipfile.ZipFile(args.template)
    scheme = theme_scheme(tz)
    if args.whitelist_from_usage:
        usage = set()
        for n in content_parts(tz):
            usage.update(c.upper() for c in
                         re.findall(r'srgbClr val="([0-9A-Fa-f]{6})"',
                                    tz.read(n).decode(errors="replace")))
        whitelist = sorted(usage)
    else:
        whitelist = sorted({v for v in scheme.values()})
    spec_fonts = args.fonts
    if spec_fonts is None:
        spec_fonts = list(theme_fonts(tz).values())
    print(f"whitelist from {args.template}: {', '.join('#'+c for c in whitelist)}")
    print(f"allowed fonts: {spec_fonts}")

    results = [audit_deck(d, whitelist, spec_fonts) for d in args.decks]

    print("\n=== SUMMARY ===")
    print(f"{'deck':<22}{'distinct':<10}{'off-whitelist':<15}offenders")
    for r in results:
        print(f"{r['deck']:<22}{r['distinct_explicit']:<10}{r['off_whitelist_explicit']:<15}"
              f"{', '.join('#'+c for c in r['offenders']) or '-'}")


if __name__ == "__main__":
    main()
