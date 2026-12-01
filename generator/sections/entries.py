"""General section made only from a text file: a title and entries (heading, meta, text, tags)."""
from .. import theme as T
from ..svg import Panel, Svg


def render(c, L):
    svg = Svg(L.w)
    y = svg.heading(L, c["title"])
    for i, e in enumerate(c["entries"]):
        if i:
            svg.line(L.x, y - 6, L.inner, .15)
            y += 22
        y = svg.paragraph(L.x, y, e["heading"], 17, 24, L.inner, "head", T.WHITE)
        if e.get("meta"):
            y = svg.paragraph(L.x, y, e["meta"], 14.5, 22, L.inner, "label", T.BLUE)
        if e.get("text"):
            y = svg.paragraph(L.x, y + 2, e["text"], L.body, L.leading, L.inner)
        if e.get("tags"):
            y = svg.chips(L.x, y - 8, e["tags"], c.get("logos", {}), L.inner) + 26
    svg.h = y + 6
    svg.panel(enter=(70, 0, 0))
    return [Panel(c["_name"], c["title"], svg)]
