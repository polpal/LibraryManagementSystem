# -*- coding: utf-8 -*-
"""banglapdf — correctly shaped Bangla (Bengali) text in ReportLab PDFs.

Quickstart:

    from banglapdf import register_fonts, bangla_style, BanglaParagraph

    register_fonts()                       # once, before building the document
    story = [BanglaParagraph("বাংলা ও English একসাথে, নিখুঁতভাবে।")]
"""
from .fonts import (register_fonts, merged_font_path, find_system_font,
                    FontNotFoundError, BANGLA_FAMILIES)
from .styles import bangla_style, BanglaParagraph, escape

__version__ = "0.2.1"
__all__ = [
    "register_fonts", "merged_font_path", "find_system_font", "FontNotFoundError",
    "BANGLA_FAMILIES", "bangla_style", "BanglaParagraph", "escape", "__version__",
]
