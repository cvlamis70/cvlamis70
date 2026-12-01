"""A row per category, with a large logo and name per tool."""
from .. import theme as T
from ..svg import Panel, Svg
from ..text import fit, wrap


def render(c, L):
    svg = Svg(L.w)
    svg.heading(L, c["title"])
    if L.mobile:
        left, cols, size, icon = 0, 4, 13.5, 34
    else:
        left, cols, size, icon = 132, 7, 13, 32
    tile = (L.inner - left) / cols
    tsize = lambda t: min(fit(w, "label", size, tile - 5) for w in t["name"].split())
    y, count = 60, 0
    for i, g in enumerate(c["groups"]):
        if i:
            svg.line(L.x, y, L.inner, .2)
        rows = [g["tools"][k:k + cols] for k in range(0, len(g["tools"]), cols)]
        heights = [icon + 24 + 15 * max(len(wrap(t["name"], "label", tsize(t), tile - 4)) for t in row) for row in rows]
        head, top = (26 if L.mobile else 0), y
        name_w = L.inner if L.mobile else left - 20
        lines = len(wrap(g["name"], "head", 14.5, name_w))
        ny = y + 26 if L.mobile else y + (sum(heights) + 4) / 2 + 5 - (lines - 1) * 9
        svg.paragraph(L.x, ny, g["name"], 14.5, 18, name_w, "head", T.BLUE)
        ty = y + head
        for row, rh in zip(rows, heights):
            for k, t in enumerate(row):
                x = L.x + left + k * tile

                def face():
                    svg.logo(t["logo"], x + (tile - icon) / 2, ty + 11, icon)
                    svg.paragraph(x + 2, ty + icon + 26, t["name"], tsize(t), 15, tile - 4, "label", T.TEXT, True)
                svg.rise(svg.captured(face), .15 + count * .035, count)
                count += 1
            ty += rh
        y = max(ty + 4, top + 18 * lines + 20)
    svg.h = y + 8
    svg.panel(enter=(-70, 0, 0))
    return [Panel("stack", c["title"], svg)]
