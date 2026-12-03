# -*- coding: utf-8 -*-
"""Font discovery, merging and registration for shaped Bangla text in ReportLab.

ReportLab's HarfBuzz shaping breaks when a shaped paragraph switches fonts
mid-word (e.g. "Python-এর"), so instead of inline font switching we merge
a Latin font and a Bangla font into a single TTF (cached in the user cache
dir) and register that merged font with ReportLab.
"""
import os
import shutil
import subprocess
import warnings
from pathlib import Path

from fontTools.merge import Merger, Options
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont

__all__ = ["register_fonts", "merged_font_path", "find_system_font",
           "FontNotFoundError", "BANGLA_FAMILIES"]

_CACHE_DIR = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "banglapdf"

_SEARCH_DIRS = [
    "/usr/share/fonts",
    "/usr/local/share/fonts",
    str(Path.home() / ".fonts"),
    str(Path.home() / ".local/share/fonts"),
]

_LATIN = {
    "regular": (["NotoSans-Regular.ttf", "DejaVuSans.ttf"], "Noto Sans"),
    "bold": (["NotoSans-Bold.ttf", "DejaVuSans-Bold.ttf"], "Noto Sans:style=Bold"),
}

#: Named Bangla font families usable as ``register_fonts(family=...)``.
#: Each entry maps weight -> (candidate filenames, fontconfig pattern).
BANGLA_FAMILIES = {
    "noto": {
        "regular": (["NotoSansBengali-Regular.ttf"], "Noto Sans Bengali"),
        "bold": (["NotoSansBengali-Bold.ttf"], "Noto Sans Bengali:style=Bold"),
    },
    "solaimanlipi": {
        "regular": (["SolaimanLipi.ttf", "SolaimanLipi_22-02-2012.ttf",
                     "SolaimanLipi_29-05-06.ttf"], "SolaimanLipi"),
        "bold": (["SolaimanLipi-Bold.ttf"], "SolaimanLipi:style=Bold"),
    },
    "lohit": {
        "regular": (["Lohit-Bengali.ttf"], "Lohit Bengali"),
        "bold": ([], None),
    },
}

_INSTALL_HINTS = {
    "noto": "sudo apt install fonts-noto-core",
    "solaimanlipi": "download SolaimanLipi from https://www.omicronlab.com/bangla-fonts.html\n"
                    "    and copy the .ttf into ~/.local/share/fonts/",
    "lohit": "sudo apt install fonts-lohit-beng-bengali",
}


class FontNotFoundError(RuntimeError):
    pass


def _fc_match(pattern):
    """Ask fontconfig for a font file; returns None if unavailable."""
    if not pattern or not shutil.which("fc-match"):
        return None
    try:
        out = subprocess.run(["fc-match", "-f", "%{file}", pattern],
                             capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return out if out.endswith((".ttf", ".otf")) else None


def find_system_font(filenames, fc_pattern=None):
    """Find `filenames` under common font dirs, honouring preference order.

    Earlier names in `filenames` win even if a later name is found in an
    earlier directory. Falls back to fontconfig when nothing matches.
    """
    found = {}
    for d in _SEARCH_DIRS:
        for root, _dirs, files in os.walk(d):
            for fn in filenames:
                if fn in files and fn not in found:
                    found[fn] = os.path.join(root, fn)
    for fn in filenames:
        if fn in found:
            return found[fn]
    return _fc_match(fc_pattern)


def _check_override(path):
    if not os.path.isfile(path):
        raise FontNotFoundError("Font file not found: %s" % path)
    return path


def _resolve_latin(weight, override):
    if override:
        return _check_override(override)
    names, pattern = _LATIN[weight]
    path = find_system_font(names, pattern)
    if not path:
        raise FontNotFoundError(
            "Could not find a %s Latin font (tried %s). On Debian/Ubuntu run:\n"
            "    sudo apt install fonts-noto-core" % (weight, names))
    return path


def _resolve_bangla(weight, override, family):
    if override:
        return _check_override(override)
    try:
        fam = BANGLA_FAMILIES[family.lower()]
    except KeyError:
        raise FontNotFoundError("Unknown Bangla font family %r. Available: %s"
                                % (family, ", ".join(sorted(BANGLA_FAMILIES))))
    names, pattern = fam[weight]
    path = find_system_font(names, pattern) if names else None
    if not path and weight == "bold":
        # e.g. Lohit ships no bold; reuse regular rather than failing
        warnings.warn("No bold variant found for Bangla family %r; "
                      "using the regular weight for bold text." % family)
        return _resolve_bangla("regular", None, family)
    if not path:
        raise FontNotFoundError(
            "Could not find the %r Bangla font (tried %s). To install:\n    %s"
            % (family, names, _INSTALL_HINTS.get(family.lower(), "install the font system-wide")))
    return path


def merged_font_path(weight="regular", latin=None, bangla=None, force=False, family="noto"):
    """Return the path of the merged Latin+Bangla TTF, building it if needed."""
    latin = _resolve_latin(weight, latin)
    bangla = _resolve_bangla(weight, bangla, family)
    _CACHE_DIR.mkdir(parents=True, exist_ok=True)
    _CACHE_FORMAT = 2  # bump to invalidate caches from older banglapdf versions
    key = "%x" % (hash((latin, bangla, os.path.getmtime(latin), os.path.getmtime(bangla),
                        _CACHE_FORMAT)) & 0xFFFFFFFF)
    out = _CACHE_DIR / ("BanglaPDF-%s-%s.ttf" % (weight.capitalize(), key))
    if force or not out.is_file():
        from fontTools.ttLib import TTFont as FTTTFont
        from fontTools.ttLib.scaleUpem import scale_upem
        # Merger refuses fonts with different unitsPerEm — rescale the Bangla
        # font to match instead of failing (e.g. DejaVu 2048 vs Lohit 769).
        scaled = None
        lf, bf = FTTTFont(latin), FTTTFont(bangla)
        if lf["head"].unitsPerEm != bf["head"].unitsPerEm:
            scale_upem(bf, lf["head"].unitsPerEm)
            scaled = out.with_name(out.stem + "-scaled-src.ttf")
            bf.save(str(scaled))
            bangla = str(scaled)
        # MATH/meta/DSIG tables are irrelevant for PDF text and can crash the merger
        opts = Options()
        opts.drop_tables = list(opts.drop_tables) + ["MATH", "meta", "DSIG"]
        merged = Merger(options=opts).merge([latin, bangla])
        # Give each merged font a unique internal name: ReportLab identifies
        # typefaces by the TTF's own name table, so two merged fonts that both
        # inherit the Latin font's name would silently collapse into one.
        fam_name = "BanglaPDF %s" % key
        full = "%s %s" % (fam_name, weight.capitalize())
        ps = full.replace(" ", "-")
        name_tbl = merged["name"]
        for nid, val in ((1, fam_name), (2, weight.capitalize()),
                         (3, ps), (4, full), (6, ps)):
            name_tbl.setName(val, nid, 3, 1, 0x409)
            name_tbl.setName(val, nid, 1, 0, 0)
        merged.save(str(out))
        if scaled:
            scaled.unlink(missing_ok=True)
    return str(out)


def register_fonts(regular="Bangla", bold="BanglaB", family="noto",
                   latin_regular=None, latin_bold=None,
                   bangla_regular=None, bangla_bold=None):
    """Merge and register Bangla-capable fonts with ReportLab.

    ``family`` picks a named Bangla font family: ``"noto"`` (default),
    ``"solaimanlipi"`` or ``"lohit"`` — see ``BANGLA_FAMILIES``. Explicit
    ``bangla_regular``/``bangla_bold`` paths override the family lookup.

    After calling this, the font names `regular` and `bold` (default
    "Bangla"/"BanglaB") are usable in any ReportLab style, and <b> tags work
    inside paragraphs via the registered font family.

    Returns (regular_name, bold_name).
    """
    pdfmetrics.registerFont(TTFont(regular, merged_font_path(
        "regular", latin_regular, bangla_regular, family=family)))
    pdfmetrics.registerFont(TTFont(bold, merged_font_path(
        "bold", latin_bold, bangla_bold, family=family)))
    registerFontFamily(regular, normal=regular, bold=bold, italic=regular, boldItalic=bold)
    return regular, bold
