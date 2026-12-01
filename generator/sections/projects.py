"""All projects in one card. The card is cut into images wherever a project has links, because an image can carry one link."""
from .. import theme as T
from ..svg import Panel, Svg, n
from ..text import fit, width


def piece(svg, open_, **where):
    """One part of the card. It only fades in, so that the parts stay joined."""
    svg.panel(open_=open_, enter=(0, 0, 0), **where)
    return svg


def buttons(L, p, gap=12):
    out, links = [], p["links"]
    k = len(links)
    for j, link in enumerate(links):
        slot, bw = L.w / k, (L.inner - gap * (k - 1)) / k
        svg, x, label, logo = Svg(slot, 52), L.x + j * (bw + gap) - j * slot, link["label"], link.get("logo")
        first, last = j == 0, j == k - 1
        size = fit(label, "head", 15, bw - 50)
        tw = width(label, "head", size)

        def face():
            svg.add(f'<rect x="{n(x)}" y="2" width="{n(bw)}" height="36" rx="7" fill="{T.CHIP if logo else T.BLUE}"/>')
            if logo:
                lx = x + (bw - tw - 28) / 2
                svg.logo(logo, lx, 10.5, 19)
                svg.text(lx + 28, 25.5, label, "head", size, T.WHITE)
            else:
                lx = x + (bw - tw - 19) / 2
                svg.text(lx, 25.5, label, "head", size, T.BG)
                svg.arrow(lx + tw + 9, 15, 10, T.BG)
        svg.base = T.LEAD
        svg.rise(svg.captured(face), .2 + j * .1)
        piece(svg, "tb" + "l" * (not first) + "r" * (not last), x=T.SIDE if first else 0, y=0, w=slot - T.SIDE * (first + last), h=52)
        out.append(Panel(f"projects-{p['_name']}-{j + 1}", f'{p["title"]}: {label}', svg, link["url"], f"{n(100 / k)}%", joined=True))
    return out


def project(svg, L, p, logos, y):
    y = svg.paragraph(L.x, y + 24, p["kind"], 13, 18, L.inner, "head", T.BLUE)
    y = svg.paragraph(L.x, y + 8, p["title"], 24, 27, L.inner, "display", T.WHITE)
    y = svg.paragraph(L.x, y - 1, p["description"], L.body, L.leading - 1, L.inner)
    return int(svg.chips(L.x, y - 9, p["tags"], logos, L.inner) if p.get("tags") else y - 10)


def render(c, L):
    out, svg, names = [], Svg(L.w), []
    svg.heading(L, c["title"])
    y, top = 60, True

    def close(last):
        svg.h = max(y + (T.GAP + 18 if last else 10), 20)
        a = T.GAP if top else 0
        piece(svg, ("" if top else "t") + ("" if last else "b"), y=a, h=svg.h - a - (T.GAP if last else 0))
        name = "projects" + (f"-part{len([1 for p in out if not p.link]) + 1}" if out else "")
        out.append(Panel(name, c["title"] if top else ", ".join(names), svg, joined=not top))

    items = c["items"]
    for i, p in enumerate(items):
        end = []
        if y and i:
            svg.line(L.x, y + 18, L.inner, .2)
            y += 18
        svg.rise(svg.captured(lambda: end.append(project(svg, L, p, c.get("logos", {}), y))), .1 + i * .12)
        y = end[0]
        names.append(p["title"])
        if p.get("links"):
            close(False)
            out += buttons(L, p)
            svg, y, top, names = Svg(L.w), 0, False, []
            svg.base = T.LEAD
            if i < len(items) - 1:
                svg.line(L.x, 0, L.inner, .2)
    if y or not names:
        close(True)
    return out
