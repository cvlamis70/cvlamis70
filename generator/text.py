"""Measures, wraps and outlines text with the fonts in assets/fonts."""
import re
from functools import lru_cache

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

from . import ROOT, BuildError
from .theme import FONTS, WORD_SPACE


class Face:
    def __init__(self, file, weight):
        path = ROOT / "assets" / "fonts" / file
        if not path.exists():
            raise BuildError(f"font not found: assets/fonts/{file}")
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
        self.hb.set_variations({"wght": weight})
        tt = TTFont(path)
        self.glyphs = tt.getGlyphSet(location={"wght": weight})
        self.order = tt.getGlyphOrder()
        self.spaced = file.startswith("Manrope")
        self.upem = tt["head"].unitsPerEm
        self.cmap = tt.getBestCmap()

    @lru_cache(None)
    def shape(self, text):
        """([(glyph, x)], total width) in font units, with kerning."""
        for c in text:
            if ord(c) not in self.cmap:
                raise BuildError(f"the font has no character {c!r} (in {text[:60]!r})")
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": True, "lnum": True})
        x, out, space = 0, [], self.cmap[32]
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            out.append((info.codepoint, x + pos.x_offset))
            wide = WORD_SPACE if self.order[info.codepoint] == space and self.spaced else 1
            x += round(pos.x_advance * wide)
        return out, x

    @lru_cache(None)
    def outline(self, gid):
        pen = SVGPathPen(self.glyphs, ntos=lambda v: str(round(v)))
        self.glyphs[self.order[gid]].draw(pen)
        return pen.getCommands()


@lru_cache(None)
def face(style):
    return Face(*FONTS[style])


def width(text, style, size):
    return face(style).shape(text)[1] * size / face(style).upem


def plain(text):
    return text.replace("**", "")


def wrap(text, style, size, max_w):
    """Lines of (x, piece, emphasised) that fit max_w. **stars** mark emphasis."""
    if text.count("**") % 2:
        raise BuildError(f"unmatched ** in {text[:60]!r}")
    words, emph = [[]], False
    for part in re.split(r"(\*\*|\s+)", text):
        if part == "**":
            emph = not emph
        elif part.isspace():
            words.append([])
        elif part:
            words[-1].append((part, emph))
    space = width(" ", style, size)
    lines, line, x = [], [], 0
    for word in filter(None, words):
        sizes = [width(t, "bold" if e else style, size) for t, e in word]
        if sum(sizes) > max_w:
            raise BuildError(f"the word {word[0][0]!r} is too long for its box")
        if line and x + space + sum(sizes) > max_w:
            lines.append(line)
            line, x = [], 0
        elif line:
            x += space
        for (t, e), w in zip(word, sizes):
            line.append((x, t, e))
            x += w
    return lines + [line] if line else lines


def fit(text, style, size, max_w):
    """The size, made smaller only if the text would not fit."""
    return min(size, size * max_w / width(text, style, size))
