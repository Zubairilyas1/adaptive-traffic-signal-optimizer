"""Unicode-capable fonts for the ReportLab PDF generators.

ReportLab's 14 built-in fonts (Times-Roman, Helvetica, Courier...) only cover
Latin-1, so Greek symbols such as α, θ, σ, Δ silently disappear from the PDF.
This module re-registers those names as the equivalent TrueType fonts shipped
with Windows (which include Greek), so generators keep using the familiar names.
If the TTFs are not found (e.g. on Linux) the built-in fonts are left in place.
"""

from __future__ import annotations

import os
from pathlib import Path

_FONT_DIR = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"

_FAMILIES = {
    # family: (regular, bold, italic, bold-italic) -> (builtin names, ttf files)
    "Times": (("Times-Roman", "Times-Bold", "Times-Italic", "Times-BoldItalic"),
              ("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf")),
    "Helvetica": (("Helvetica", "Helvetica-Bold", "Helvetica-Oblique", "Helvetica-BoldOblique"),
                  ("arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf")),
    "Courier": (("Courier", "Courier-Bold", "Courier-Oblique", "Courier-BoldOblique"),
                ("cour.ttf", "courbd.ttf", "couri.ttf", "courbi.ttf")),
}

_done = False


def register_unicode_fonts() -> bool:
    """Map built-in font names to Unicode TTFs. Returns True if any family was mapped."""
    global _done
    if _done:
        return True
    from reportlab.lib.fonts import addMapping
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    mapped = False
    for family, (names, files) in _FAMILIES.items():
        paths = [_FONT_DIR / f for f in files]
        if not all(p.exists() for p in paths):
            continue
        for name, path in zip(names, paths):
            pdfmetrics.registerFont(TTFont(name, str(path)))
        # keep <b>/<i> markup inside paragraphs working
        addMapping(names[0], 0, 0, names[0])
        addMapping(names[0], 1, 0, names[1])
        addMapping(names[0], 0, 1, names[2])
        addMapping(names[0], 1, 1, names[3])
        mapped = True
    _done = mapped
    return mapped
