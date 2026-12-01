"""Name, tagline and portrait. The name slides in when the page opens."""
import base64

from .. import ROOT, BuildError
from .. import theme as T
from ..svg import Panel, Svg, n
from ..text import fit, width


def portrait(svg, L, path, x, y, size, across, down):
    """The photo, melting into the card. across and down are where the fades end, as shares of its size."""
    file = ROOT / path
    if not file.exists():
        raise BuildError(f"photo not found: {path}")
    mime = "png" if file.suffix.lower() == ".png" else "jpeg"
    stop = lambda at, opacity: f'<stop offset="{at:.3f}" stop-color="{T.PANEL}" stop-opacity="{opacity}"/>'
    sides = stop(0, 1) + stop(across * .25, .96) + stop(across * .6, .55) + stop(across, 0)
    if L.mobile:  # in the middle of the card, so it fades on both sides
        sides += stop(1 - across, 0) + stop(1 - across * .6, .55) + stop(1 - across * .25, .96) + stop(1, 1)
    svg.define(f'<linearGradient id="across">{sides}</linearGradient>'
               f'<linearGradient id="down" y1="1" y2="0" x2="0">{stop(0, 1)}{stop(down * .5, .5)}{stop(down, 0)}</linearGradient>')
    svg.define(f'<clipPath id="corner"><rect x="{T.SIDE + 1}" y="{T.GAP + 1}" width="{L.w - 2 * T.SIDE - 2}" height="{svg.h - 2 * T.GAP - 2}" rx="{T.RADIUS - 1}"/></clipPath>')
    box = f'x="{x}" y="{y}" width="{size}" height="{size}"'
    svg.define(f'<clipPath id="frame"><rect x="{x + 1}" y="{y + 1}" width="{size - 2}" height="{size - 2}"/></clipPath>')
    svg.rule("@keyframes fade{from{opacity:0}}.fade{animation:fade 1.4s ease-out backwards}"
             f"@keyframes settle{{from{{transform:scale(1.06)}}}}.settle{{transform-origin:{n(x + size / 2)}px {n(y + size)}px;animation:settle 2.4s {T.EASE} backwards}}")
    svg.add(f'<g clip-path="url(#corner)"><g class="fade"><g clip-path="url(#frame)"><image class="settle" {box} preserveAspectRatio="xMidYMid slice" '
            f'href="data:image/{mime};base64,{base64.b64encode(file.read_bytes()).decode()}"/></g>'
            f'<rect {box} fill="url(#across)"/><rect {box} fill="url(#down)"/></g></g>')


def render(c, L):
    first, last, tag = c["first_name"], c["last_name"], c["tagline"]
    if L.mobile:
        svg, room = Svg(L.w, 470), L.inner
        portrait(svg, L, c["photo"], 60, 0, 300, .22, .3)
        x, y, size, tsize = L.x, 334, fit(first, "display", 62, room), 21
    else:
        svg, room = Svg(L.w, 284), 440
        portrait(svg, L, c["photo"], 564, 4, 280, .5, .1)
        x, y, size, tsize = L.x + 6, 122, fit(first, "display", 78, room), 22
    svg.panel()
    svg.base = .1
    svg.slide(x - 3, y, first, "display", size, T.WHITE, -1, 1, .3)
    svg.slide(x, y + size * .88, last, "display", size, T.WHITE, 1, 1, .5)
    tsize, ty = fit(tag, "label", tsize, room), y + size * .88 + 44
    svg.slide(x, ty, tag, "label", tsize, T.BLUE, -1, .8, 1.2)
    svg.rule(f"@keyframes draw{{from{{transform:scaleX(0)}}}}.under{{transform-origin:{x}px 0;animation:draw .9s {T.EASE} 1.6s backwards}}")
    svg.add(f'<rect class="under" x="{x}" y="{n(ty + 14)}" width="{n(width(tag, "label", tsize))}" height="2" fill="{T.BLUE}"/>')
    return [Panel("banner", f"{first} {last}. {tag}.", svg)]
