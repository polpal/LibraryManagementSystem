# -*- coding: utf-8 -*-
"""Paragraph styles and helpers with HarfBuzz shaping enabled."""
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph

from .fonts import register_fonts

__all__ = ["bangla_style", "BanglaParagraph", "escape"]

_registered = False


def _ensure_fonts():
    global _registered
    if not _registered:
        from reportlab.pdfbase import pdfmetrics
        try:
            pdfmetrics.getFont("Bangla")   # honour an earlier register_fonts(family=...)
        except Exception:
            register_fonts()
        _registered = True


def escape(text):
    """Escape characters that ReportLab paragraph markup would misparse."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def bangla_style(name="BanglaBody", bold=False, **kwargs):
    """A ParagraphStyle preconfigured for correctly shaped Bangla text.

    Any ParagraphStyle keyword (fontSize, leading, textColor, alignment,
    spaceBefore, ...) can be overridden. `shaping=1` is what makes ReportLab
    run HarfBuzz — without it Bangla conjuncts and kars render broken.
    """
    _ensure_fonts()
    opts = dict(fontName="BanglaB" if bold else "Bangla", fontSize=11, shaping=1)
    opts.setdefault("leading", round(1.55 * kwargs.get("fontSize", opts["fontSize"]), 1))
    opts.update(kwargs)
    if "fontSize" in kwargs and "leading" not in kwargs:
        opts["leading"] = round(1.55 * kwargs["fontSize"], 1)
    return ParagraphStyle(name, **opts)


def BanglaParagraph(text, style=None, markup=False, **style_overrides):
    """A ReportLab Paragraph that renders Bangla correctly.

    By default `text` is treated as plain text (markup-safe). Pass
    `markup=True` to use ReportLab inline tags like <b>...</b> yourself —
    then you must escape &, < and > in the content manually.
    """
    _ensure_fonts()
    if style is None:
        style = bangla_style(**style_overrides)
    return Paragraph(text if markup else escape(text), style)
