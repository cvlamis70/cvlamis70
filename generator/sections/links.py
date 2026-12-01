"""Row of social buttons. Each is its own image because an image can carry one link."""
from .. import theme as T
from ..svg import Panel, Svg, n
from ..text import fit, width


def render(c, L):
    links, gap = c["links"], 12
    k = len(links)
    slot, bw = L.w / k, (L.w - 2 * T.SIDE - gap * (k - 1)) / k
    out = []
    for i, link in enumerate(links):
        svg, label = Svg(slot, 90 if L.mobile else 62), link["label"]
        x = T.SIDE + i * (bw + gap) - i * slot
        svg.base = .3 + i * .08
        svg.panel(x=x, w=bw, fill=T.CHIP, enter=(0, 40, .15 + i * .08))

        def face():
            if L.mobile:
                svg.logo(link["logo"], x + bw / 2 - 15, 18, 30)
                svg.text(x + bw / 2, 69, label, "label", fit(label, "label", 16, bw - 8), T.WHITE, "middle")
            else:
                size = fit(label, "label", 16, bw - 70)
                lx = x + (bw - 38 - width(label, "label", size)) / 2
                svg.logo(link["logo"], lx, 17, 28)
                svg.text(lx + 38, 36.5, label, "label", size, T.WHITE)
        svg.rise(svg.captured(face), .1, i)
        out.append(Panel(f"link-{i + 1}", label, svg, link["url"], f"{n(100 / k)}%"))
    return out
