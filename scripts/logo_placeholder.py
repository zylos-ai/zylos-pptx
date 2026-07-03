#!/usr/bin/env python3
"""Overwrite logo/image PNGs with same-size gray {{Logo}} placeholder boxes.

Usage: python3 logo_placeholder.py <image.png> [image2.png ...]
Preserves pixel dimensions and transparency so slide geometry is unaffected.
"""
import sys
from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'

for p in sys.argv[1:]:
    w, h = Image.open(p).size
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    m = max(2, min(w, h) // 20)
    d.rounded_rectangle([m, m, w - m, h - m], radius=min(w, h) // 8,
                        fill=(229, 231, 235, 255), outline=(157, 163, 167, 255), width=2)
    label = '{{Logo}}'
    f = ImageFont.truetype(FONT, max(12, min(h // 3, w // 8)))
    bb = d.textbbox((0, 0), label, font=f)
    d.text(((w - bb[2] + bb[0]) / 2, (h - bb[3] + bb[1]) / 2), label, font=f,
           fill=(107, 114, 128, 255))
    im.save(p)
    print(f'{p} {w}x{h} replaced')
