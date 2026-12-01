"""Joins the cards into README.md: one line per card. Knows nothing about individual sections."""
from html import escape

HEAD = "<!-- Made by generator/build.py from the files in content/. Do not edit by hand. -->\n"


def file(p, layout):
    return f"{p.name}.svg" if layout == "desktop" else f"{p.name}-{layout}.svg"


def join(panels):
    out, row = [], 0
    for p in panels:
        folder = p.remote or "cards"
        tag = (f'<picture><source media="(max-width: 640px)" srcset="{folder}/{file(p, "mobile")}">'
               f'<img src="{folder}/{file(p, "desktop")}" width="{p.width}" align="top" alt="{escape(p.alt)}"></picture>')
        tag = f'<a href="{escape(p.link)}">{tag}</a>' if p.link else tag
        # images that share a row stay on one line: a line break between them would show as a gap
        out.append(tag if row > .1 else "\n" + tag)
        row += float(p.width[:-1])
        row = 0 if row > 99.5 else row
    return HEAD + '<p align="center">' + "".join(out) + "\n</p>\n"
