"""A paragraph, then points with a blue marker."""
from .. import theme as T
from ..svg import Panel, Svg


def render(c, L):
    svg, rows = Svg(L.w), c.get("rows", [])
    y = svg.heading(L, c["title"])
    y = svg.paragraph(L.x, y, c["text"], L.body, L.leading, L.inner) + 5
    for i, row in enumerate(rows):
        svg.rise(f'<rect x="{L.x}" y="{y - 9}" width="7" height="7" fill="{T.BLUE}"/>', .3 + i * .1)
        y = svg.paragraph(L.x + 20, y, row["text"], L.body, L.leading, L.inner - 20) + 4
    svg.h = y + 4
    svg.panel(enter=(-70, 0, 0))
    return [Panel("about", c["title"], svg)]
