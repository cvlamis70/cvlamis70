# How to change the profile page

Edit files in `content/` and push to `main`. The **Build page** workflow redraws the images and updates the root `README.md`; never edit that file or `cards/` by hand. You can do all of this in GitHub's web editor.

| To change | Edit |
|---|---|
| Name, tagline, photo | `content/profile.toml` |
| Social buttons | `content/links.toml`, with the logo in `assets/logos/` |
| About me | `content/about.toml` |
| A tool | one line in `content/stack.toml`, plus its logo (`.svg` or `.png`) in `assets/logos/` |
| A project | a file in `content/projects/`; the number at the start of its name sets the order |
| Order of sections | `content/page.toml` |
| Colours, fonts, speeds | `generator/theme.py` |

Put `**double stars**` around words that should be blue. Use it sparingly.

## A new project

`content/projects/5-my-project.toml`:

```toml
title = "Project name"
kind = "Personal project"
description = "What it does, with **key words** in blue."
tags = ["PyTorch", "Docker"]
links = [{ label = "Code", logo = "github", url = "https://github.com/..." }]   # optional
```

## A new section

`content/education.toml`:

```toml
title = "Education"

[[entries]]
heading = "Degree"
meta = "University, years"        # optional
text = "Details."                 # optional
tags = ["Deep Learning"]          # optional
```

Then add it where you want it in `content/page.toml`:

```toml
[[sections]]
section = "entries"
file = "education.toml"
```

## On your computer (Python 3.11 or newer)

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m generator.build preview
.venv/Scripts/python -m generator.build contributions preview/output --public
.venv/Scripts/python -m unittest discover -s generator/tests -t .
python -m http.server 8765
```

Then open <http://localhost:8765/preview/index.html>.

The contribution section is separate: the **Contributions** workflow redraws it three times a day (03:17, 11:17 and 19:17 UTC), and on every push to `main`, and publishes it to the `output` branch.
