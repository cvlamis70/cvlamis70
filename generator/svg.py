"""SVG document plus the shared parts: rules, sliding text, arrows, logos."""
import base64
import re
from dataclasses import dataclass
from html import escape

from . import ROOT, BuildError
from . import theme as T
from .text import face, width, wrap


def n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".") if v % 1 else str(int(v))


@dataclass
class Panel:
    name: str
    alt: str
    svg: "Svg | None" = None
    link: str = ""
    width: str = "100%"
    joined: bool = False  # continues the card above it
    remote: str = ""   # folder URL, for images that are not stored next to the README


class Svg:
    def __init__(self, w, h=0):
        self.w, self.h = w, h
        self.parts, self.defs, self.css, self.glyph_ids = [], [], [], {}
        self.lead, self.enter, self.base = 0, None, 0  # when this image's turn comes; (dx, dy, delay) of the card's entrance; wait before what is inside it
        self.boxes = []  # (left, right, text) of everything written, checked by the tests

    def add(self, s):
        self.parts.append(s)

    def define(self, s):
        if s not in self.defs:
            self.defs.append(s)

    def rule(self, s):
        if s not in self.css:
            self.css.append(s)

    def captured(self, draw):
        """Runs draw() and returns what it added, instead of adding it."""
        keep, self.parts = self.parts, []
        draw()
        out, self.parts = "".join(self.parts), keep
        return out

    # ---------------------------------------------------------- text
    def outlines(self, x, y, s, style, size):
        """([(glyph id, x)], transform) that places a piece of text."""
        f = face(style)
        out, k = [], size / f.upem
        for gid, gx in f.shape(s)[0]:
            if f.outline(gid):
                key = (style, gid)
                if key not in self.glyph_ids:
                    self.glyph_ids[key] = f"g{len(self.glyph_ids)}"
                    self.defs.append(f'<path id="{self.glyph_ids[key]}" d="{f.outline(gid)}"/>')
                out.append((self.glyph_ids[key], gx))
        return out, f"translate({n(x)} {n(y)}) scale({k:.5f} {-k:.5f})"

    def glyphs(self, x, y, s, style, size, fill, anchor="start"):
        w = width(s, style, size)
        x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
        placed, transform = self.outlines(x, y, s, style, size)
        self.boxes.append((x, x + w, s))
        return f'<g transform="{transform}" fill="{fill}">' + "".join(f'<use href="#{i}" x="{gx}"/>' for i, gx in placed) + "</g>"

    def text(self, *args):
        self.add(self.glyphs(*args))

    def paragraph(self, x, y, s, size, leading, max_w, style="body", fill=T.TEXT, center=False):
        """Wrapped text. Returns the baseline after the last line."""
        for line in wrap(s, style, size, max_w):
            dx0 = 0
            if center:
                lx, t, e = line[-1]
                dx0 = (max_w - lx - width(t, "bold" if e else style, size)) / 2
            for dx, t, emph in line:
                self.text(x + dx0 + dx, y, t, "bold" if emph else style, size, T.BLUE if emph else fill)
            y += leading
        return y

    # ---------------------------------------------------------- parts
    def line(self, x, y, w, delay=0.0):
        """Thin rule that draws itself once, from left to right."""
        self.rule(f"@keyframes draw{{from{{transform:scaleX(0)}}}}.draw{{animation:draw 1.1s {T.EASE} backwards}}")
        self.add(f'<rect class="draw" style="transform-origin:{n(x)}px 0;animation-delay:calc(var(--d) + {self.base + delay:.2f}s)" x="{n(x)}" y="{n(y)}" width="{n(w)}" height="1" fill="{T.RULE}"/>')

    def slide(self, x, y, s, style, size, fill, side=-1, seconds=.9, delay=0.0):
        """Text that slides in sideways from behind a mask of its own size. At rest it is simply in place."""
        w, bleed, k = width(s, style, size), size * .1, f"s{len(self.css)}"
        self.define(f'<clipPath id="{k}m"><rect x="{n(x - bleed)}" y="{n(y - size)}" width="{n(w + 2 * bleed)}" height="{n(size * 1.35)}"/></clipPath>')
        self.rule(f"@keyframes {k}{{from{{transform:translateX({n(side * (w + 2 * bleed))}px)}}}}.{k}{{animation:{k} {seconds}s {T.EASE} calc(var(--d) + {self.base + delay:.2f}s) backwards}}")
        self.add(f'<g clip-path="url(#{k}m)"><g class="{k}">{self.glyphs(x, y, s, style, size, fill)}</g></g>')

    def panel(self, x=T.SIDE, y=T.GAP, w=None, h=None, fill=T.PANEL, enter=(0, 46, 0), open_=""):
        """The solid card behind a section. The whole card enters from (dx, dy) after a delay.
        open_ lists the sides (t b l r) that continue into the next image."""
        self.enter = enter
        w = self.w - 2 * T.SIDE if w is None else w
        h = self.h - 2 * T.GAP if h is None else h
        x, w = x - 60 * ("l" in open_), w + 60 * (("l" in open_) + ("r" in open_))
        y, h = y - 60 * ("t" in open_), h + 60 * (("t" in open_) + ("b" in open_))
        self.parts.insert(0, f'<rect x="{n(x + .5)}" y="{n(y + .5)}" width="{n(w - 1)}" height="{n(h - 1)}" rx="{T.RADIUS}" fill="{fill}" stroke="{T.EDGE}"/>')

    def heading(self, L, s):
        """A section's name, sliding in above a rule. Returns the first baseline of the content."""
        self.base = T.LEAD
        self.slide(L.x, 44, s, "display", 30, T.WHITE, delay=.1)
        self.line(L.x, 59, L.inner, .2)
        return 87

    def rise(self, inner, delay=0.0, wave=None):
        """Settles upwards once, so a row of logos arrives one after another."""
        self.rule(f"@keyframes rise{{from{{opacity:0;transform:translateY(16px)}}}}.rise{{animation:rise .7s {T.EASE} backwards}}")
        if wave is not None:  # afterwards a small hop passes along the row, every few seconds
            self.rule("@keyframes hop{0%,92%,100%{transform:none}96%{transform:translateY(-5px)}}.hop{animation:hop 7s ease-in-out infinite}")
            inner = f'<g class="hop" style="animation-delay:{wave * .07:.2f}s">{inner}</g>'
        self.add(f'<g class="rise" style="animation-delay:calc(var(--d) + {self.base + delay:.2f}s)">{inner}</g>')

    def chips(self, x, y, names, logos, max_w, size=13.5):
        """Tags with the tool's logo where there is one. Returns the y below the last row."""
        cx, h = x, 28
        for i, t in enumerate(names):
            pad = 22 if t in logos else 0
            w = width(t, "label", size) + pad + 18
            if cx > x and cx + w > x + max_w:
                cx, y = x, y + h + 6

            def chip():
                self.add(f'<rect x="{n(cx)}" y="{n(y)}" width="{n(w)}" height="{h}" rx="6" fill="{T.CHIP}"/>')
                if pad:
                    self.logo(logos[t], cx + 8, y + 6, 16)
                self.text(cx + 9 + pad, y + 19, t, "label", size, T.TEXT)
            self.rise(self.captured(chip), .1 + i * .05)
            cx += w + 6
        return y + h

    def arrow(self, x, y, size, color=T.BLUE):
        self.add(f'<path transform="translate({n(x)} {n(y)}) scale({n(size / 10)})" d="M1 9 9 1M2.500 1H9v6.500" fill="none" stroke="{color}" stroke-width="1.300"/>')

    def logo(self, name, x, y, size):
        for ext, mime in (("svg", "svg+xml"), ("png", "png")):
            p = ROOT / "assets" / "logos" / f"{name}.{ext}"
            if p.exists():
                data = p.read_bytes()
                if ext == "svg":
                    data = re.sub(r"\s+", " ", re.sub(r"<\?xml.*?\?>|<!DOCTYPE.*?>|<!--.*?-->", "", data.decode("utf-8"), flags=re.S)).strip().encode()
                key = "l-" + re.sub(r"\W", "", name)
                self.define(f'<image id="{key}" width="40" height="40" href="data:image/{mime};base64,{base64.b64encode(data).decode()}"/>')
                self.add(f'<use href="#{key}" transform="translate({n(x)} {n(y)}) scale({n(size / 40)})"/>')
                return
        raise BuildError(f"logo not found: assets/logos/{name}.svg or .png")

    def render(self, alt=""):
        body = "".join(self.parts)
        if self.enter:
            dx, dy, delay = self.enter
            self.rule(f"@keyframes enter{{from{{opacity:0;transform:translate({n(dx)}px,{n(dy)}px)}}}}.enter{{animation:enter .9s {T.EASE} calc(var(--d) + {delay:.2f}s) backwards}}")
            body = f'<g class="enter">{body}</g>'
        css = "".join(self.css)
        if css:
            css = f":root{{--d:{self.lead:.2f}s}}" + css
            css += "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        # the black reaches past the edges, so rounding to whole pixels never shows the page behind
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{n(self.w)}" height="{n(self.h)}" viewBox="0 0 {n(self.w)} {n(self.h)}" preserveAspectRatio="none" role="img">'
                f'<title>{escape(alt)}</title><style>{css}</style><defs>{"".join(self.defs)}</defs>'
                f'<rect x="-9" y="-9" width="{n(self.w + 18)}" height="{n(self.h + 18)}" fill="{T.BG}"/>{body}</svg>\n')

