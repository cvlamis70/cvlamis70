"""Builds the profile page from content/.

  python -m generator.build                  draw every card and write README.md
  python -m generator.build check            fail if the generated files are out of date
  python -m generator.build preview          also write preview/index.html
  python -m generator.build contributions D  draw the contribution images into folder D
                                             (needs GITHUB_TOKEN, or --public for a public copy of the data)
"""
import importlib
import re
import sys
import tomllib

from . import ROOT, BuildError, contributions, readme
from .theme import LAYOUTS

OUT = ROOT / "cards"


class Content(dict):
    """A table from a content file. A missing field is reported with the file's name."""
    def __init__(self, data, where):
        super().__init__({k: nest(v, where) for k, v in data.items()})
        self.where = where

    def __missing__(self, key):
        raise BuildError(f'{self.where}: the field "{key}" is missing')


def nest(v, where):
    if isinstance(v, dict):
        return Content(v, where)
    return [nest(x, where) for x in v] if isinstance(v, list) else v


def load(path):
    where = f"content/{path.parent.name + '/' if path.parent.name != 'content' else ''}{path.name}"
    if not path.exists():
        raise BuildError(f"{where}: file not found")
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except tomllib.TOMLDecodeError as e:
        raise BuildError(f"{where}: {e}")
    check_links(data, where)
    data["_name"] = re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-")
    return Content(data, where)


def check_links(v, where):
    if isinstance(v, list):
        for x in v:
            check_links(x, where)
    elif isinstance(v, dict):
        for k, x in v.items():
            if k == "url" and not re.match(r"(https://|mailto:)\S+$", str(x)):
                raise BuildError(f"{where}: a url must start with https:// or mailto: (found {x!r})")
            check_links(x, where)


def number(path):
    """Files sort by the number their name starts with, so 10 comes after 9."""
    m = re.match("[0-9]+", path.name)
    return (int(m[0]) if m else float("inf"), path.name)


def panels(content, layout):
    out = []
    stack = load(content / "stack.toml") if (content / "stack.toml").exists() else {}
    logos = {t["name"]: t["logo"] for g in stack.get("groups", []) for t in g["tools"]}
    for s in load(content / "page.toml")["sections"]:
        name = s["section"]
        if not re.fullmatch(r"[a-z_]+", name) or not (ROOT / "generator" / "sections" / f"{name}.py").exists():
            raise BuildError(f'content/page.toml: there is no section called "{name}"')
        render = importlib.import_module(f"generator.sections.{name}").render
        file = content / s.get("file", f"{name}.toml")
        data = load(file)
        try:
            if "folder" in data:
                data["items"] = [load(p) for p in sorted((content / data["folder"]).glob("*.toml"), key=number)]
            data["logos"] = logos  # so tags can show the logos listed in stack.toml
            out += render(data, layout)
        except BuildError as e:
            raise BuildError(str(e) if str(e).startswith("content/") else f"content/{file.name}: {e}")
        except (TypeError, AttributeError, KeyError) as e:
            raise BuildError(f"content/{file.name}: a field has the wrong form ({e})")
    turn = 0
    for i, p in enumerate(out):
        turn += i > 0 and not p.joined
        if p.svg and i:
            p.svg.lead = min(.15 + turn * .18, 2.4)  # the cards enter one after another, down the page
    names = [p.name for p in out]
    for x in names:
        if names.count(x) > 1:
            raise BuildError(f'content/page.toml: two sections are both named "{x}"; give their files different names')
    return out


def make(content=ROOT / "content"):
    """{path: text} of everything that is generated. Nothing is written until all of it has succeeded."""
    files, page = {}, None
    for layout in LAYOUTS:
        ps = panels(content, layout)
        page = page or ps
        for p in ps:
            if p.svg:
                files[OUT / readme.file(p, layout.name)] = p.svg.render(p.alt)
    files[ROOT / "README.md"] = readme.join(page)
    return files


PREVIEW = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><style>
body{margin:0;background:#0d1117;font:16px/1.5 sans-serif}@media(prefers-color-scheme:light){body{background:#fff}}
.box{max-width:846px;margin:16px auto;padding:0 16px}p{margin:0}a{text-decoration:none}
img{max-width:100%;box-sizing:content-box;border-style:none}img[align=top]{vertical-align:top}</style><div class="box">"""


def main(args):
    if args[:1] == ["contributions"]:
        return contributions.main(args[1:], load(ROOT / "content" / "contributions.toml"))
    files = make()
    if args[:1] == ["check"]:
        stale = [p.name for p, s in files.items() if not p.exists() or p.read_text(encoding="utf-8") != s]
        stale += [p.name for p in OUT.glob("*.svg") if p not in files]
        if stale:
            raise BuildError("out of date: " + ", ".join(stale))
        return print("up to date")
    OUT.mkdir(parents=True, exist_ok=True)
    for p in OUT.glob("*.svg"):
        if p not in files:
            p.unlink()
    for p, s in files.items():
        p.write_text(s, encoding="utf-8", newline="\n")
    print(f"{len(files) - 1} images and README.md written")
    if args[:1] == ["preview"]:
        (ROOT / "preview").mkdir(exist_ok=True)
        page = re.sub(r"https://raw\.githubusercontent\.com/[^/]+/[^/]+/output", "/preview/output", files[ROOT / "README.md"])
        (ROOT / "preview" / "index.html").write_text(PREVIEW + page.replace('"cards/', '"/cards/'), encoding="utf-8")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except BuildError as e:
        sys.exit(f"Build stopped. {e}")
