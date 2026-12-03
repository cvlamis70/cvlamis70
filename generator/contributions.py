"""Contribution stats and snake, drawn from GitHub's own calendar."""
import datetime as dt
import json
import os
import urllib.request
from collections import deque
from pathlib import Path

from . import BuildError
from . import theme as T
from .svg import Svg, n
from .text import fit, width

ONE = dt.timedelta(days=1)
DAY = dt.date.fromisoformat


# --- data ---
def get(*request):
    with urllib.request.urlopen(urllib.request.Request(*request), timeout=60) as r:
        return json.load(r)


def fetch(login, token):
    """(last-year total, {date: (count, level)} of the calendar, {date: count} since the account began)"""
    level = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

    def ask(period=""):
        q = ("query($l:String!){user(login:$l){createdAt contributionsCollection%s{contributionCalendar{totalContributions "
             "weeks{contributionDays{date contributionCount contributionLevel}}}}}}" % period)
        body = get("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"l": login}}).encode(),
                   {"Authorization": f"bearer {token}", "User-Agent": "profile-readme"})
        user = (body.get("data") or {}).get("user")
        if body.get("errors") or not user:
            raise BuildError(f"GitHub returned no data: {body.get('errors')}")
        cal = user["contributionsCollection"]["contributionCalendar"]
        days = {d["date"]: (d["contributionCount"], level[d["contributionLevel"]]) for w in cal["weeks"] for d in w["contributionDays"]}
        return user["createdAt"], cal["totalContributions"], days
    created, total, year = ask()
    if not year:
        raise BuildError("GitHub returned an empty calendar")
    today, every = max(year), {}
    for y in range(int(created[:4]), int(today[:4]) + 1):
        every.update(ask(f'(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z")')[2])
    every.update(year)
    return total, year, {d: c for d, (c, _) in every.items() if d <= today}


def fetch_public(login):
    """The same from a public copy of GitHub's data, for use without a token. Without no-cache it can be an hour old."""
    base, head = f"https://github-contributions-api.jogruber.de/v4/{login}?y=", {"User-Agent": "profile-readme", "Cache-Control": "no-cache"}
    last, every = get(base + "last", None, head), get(base + "all", None, head)
    year = {d["date"]: (d["count"], d["level"]) for d in last["contributions"]}
    days = {d["date"]: d["count"] for d in every["contributions"] if d["date"] <= max(year)}
    return last["total"]["lastYear"], year, {**days, **{d: c for d, (c, _) in year.items()}}


def validate(total, year):
    if not 358 <= len(year) <= 373:
        raise BuildError(f"the calendar has {len(year)} days instead of a year")
    if sum(c for c, _ in year.values()) != total:
        raise BuildError("the calendar does not add up to GitHub's total")


def streaks(days, today):
    """((length, first, last) now, same for the longest). An empty today does not end the streak."""
    runs = []
    for d in sorted(k for k, c in days.items() if c):
        if runs and DAY(d) - DAY(runs[-1][2]) == ONE:
            runs[-1] = (runs[-1][0] + 1, runs[-1][1], d)
        else:
            runs.append((1, d, d))
    none = (0, today, today)
    now = runs[-1] if runs and DAY(today) - DAY(runs[-1][2]) <= ONE else none
    return now, max(runs, key=lambda r: r[0], default=none)


def span(run, today):
    def one(s):
        d = DAY(s)
        return f"{d:%b} {d.day}" + ("" if s[:4] == today[:4] else f", {d.year}")
    return one(run[1]) if run[1] == run[2] else f"{one(run[1])} – {one(run[2])}"


# --- snake ---
LENGTH = 5
WAVE = .3, 1.2, .6  # the calendar fills in week by week: wait after the heading, time to sweep the year, time for one week to settle


def place(year, weeks):
    """{date: (column, row)}. A calendar wider than `weeks` folds into blocks, one empty row apart."""
    start = DAY(min(year))
    sunday = start - ONE * ((start.weekday() + 1) % 7)
    out = {}
    for d in year:
        w, r = divmod((DAY(d) - sunday).days, 7)
        out[d] = (w % weeks, r + 8 * (w // weeks))
    return out


def route(food, cols, rows):
    """The cells the snake visits, one step at a time: always the nearest food, never through its own body."""
    home = (-1, 0)
    path, left = [home], set(food)

    def go(goal):
        body = path[-LENGTH:-1]
        came, todo = {path[-1]: None}, deque([(path[-1], 0)])
        while todo:
            cell, dist = todo.popleft()
            if dist and goal(cell):
                out = []
                while came[cell]:
                    out.append(cell)
                    cell = came[cell]
                return out[::-1]
            for dx, dy in ((1, 0), (0, 1), (0, -1), (-1, 0)):
                c = (cell[0] + dx, cell[1] + dy)
                # a body cell is free again once the tail has moved past it
                if -1 <= c[0] <= cols and -1 <= c[1] <= rows and c not in came and c not in body[dist + 1:]:
                    came[c] = cell
                    todo.append((c, dist + 1))
        raise BuildError("the snake is trapped")

    while left:
        path += (step := go(left.__contains__))
        left -= set(step)
    return path + go(home.__eq__) if len(path) > 1 else path


def draw_calendar(svg, year, x, y, w, weeks):
    """Returns the y below the calendar."""
    at = place(year, weeks)
    cols, rows = max(c for c, _ in at.values()) + 1, max(r for _, r in at.values()) + 1
    pitch, label_gap = w / weeks, 24
    size = pitch * .8
    level = {at[d]: l for d, (_, l) in year.items()}

    def pos(c):
        block = min(max(c[1], 0) // 8, (rows - 1) // 8)  # later blocks leave room for their month labels
        return x + c[0] * pitch, y + 12 + c[1] * pitch + block * label_gap

    first = sorted(year)[0]
    month, last = None, {}
    for d in sorted(year):
        (c, r), m = at[d], d[:7]
        block = r // 8
        if m != month:
            month = m
            if d == first and DAY(d).day > 14:
                continue  # only the end of this month is shown; its label would push out the next one
            # a month that starts mid-week is labelled above that week; skip labels that would touch
            lx = x + c * pitch
            if lx - last.get(block, -99) > 32 and lx + 22 < x + w:
                last[block] = lx
                svg.text(lx, y + block * (8 * pitch + label_gap), f"{DAY(d):%b}", "label", 12, T.MUTED)

    svg.define(f'<rect id="cell" width="{n(size)}" height="{n(size)}" rx="2"/>')
    week = {}  # column: its cells, so that each week can enter on its own
    for c in level:
        px, py = pos(c)
        week.setdefault(c[0], []).append(f'<use href="#cell" x="{n(px)}" y="{n(py)}" fill="{T.LEVELS[0]}"/>')
    wait, sweep, settle = WAVE
    starts = lambda col: svg.base + wait + sweep * max(col, 0) / cols
    snake_starts = starts(cols) + settle   # once the last week has landed
    svg.rule(f"@keyframes wave{{from{{opacity:0;transform:translateY(8px)}}}}.w{{animation:wave {settle}s {T.EASE} backwards}}")
    snake = []

    food = [c for c, l in level.items() if l]
    path = route(food, cols, rows)
    steps = len(path) - 1
    if steps:
        step = T.SNAKE_STEP
        seconds = steps * step + 4                       # a pause at the end, when the cells refill
        pct = lambda i: i * step / seconds * 100
        refill = 100 - 200 / seconds                     # two seconds before the loop ends
        when = {}
        for i, c in enumerate(path):
            when.setdefault(c, i)
        svg.rule(f".e{{animation:0s linear infinite;animation-duration:{seconds:.1f}s;animation-delay:calc(var(--d) + {snake_starts:.2f}s)}}")
        for k, c in enumerate(food):
            a, (px, py) = pct(when[c]), pos(c)
            svg.css.append(f"@keyframes e{k}{{0%,{a:.2f}%{{opacity:1}}{a + .01:.2f}%,{refill:.2f}%{{opacity:0}}100%{{opacity:1}}}}.e{k}{{animation-name:e{k}}}")
            week[c[0]].append(f'<use class="e e{k}" href="#cell" x="{n(px)}" y="{n(py)}" fill="{T.LEVELS[level[c]]}"/>')
        keys = []
        for i, c in enumerate(path):
            turn = i in (0, steps) or (path[i + 1][0] - c[0], path[i + 1][1] - c[1]) != (c[0] - path[i - 1][0], c[1] - path[i - 1][1])
            if turn or (rows > 8 and c[1] % 8 in (0, 7)):  # also the rows on both sides of a fold
                px, py = pos(c)
                keys.append(f"{pct(i):.3f}%{{transform:translate({n(px)}px,{n(py)}px)}}")
        hx, hy = (n(v) for v in pos(path[0]))
        svg.css.append(f"@keyframes s{{{''.join(keys)}100%{{transform:translate({hx}px,{hy}px)}}}}"
                       f".s{{transform:translate({hx}px,{hy}px);animation:s {seconds:.1f}s linear infinite}}")
        for i in reversed(range(LENGTH)):
            inset = size * .04 * i
            s = size - 2 * inset
            snake.append(f'<g class="s" style="animation-delay:calc(var(--d) + {snake_starts + i * step:.2f}s)"><rect x="{n(inset)}" y="{n(inset)}" width="{n(s)}" height="{n(s)}" rx="2" '
                         f'fill="{T.SNAKE if i else T.SNAKE_HEAD}"/></g>')
    for col in sorted(week):
        svg.add(f'<g class="w" style="animation-delay:calc(var(--d) + {starts(col):.2f}s)">{"".join(week[col])}</g>')
    if snake:  # it waits at the start of the first week, so it arrives with it
        svg.add(f'<g class="w" style="animation-delay:calc(var(--d) + {starts(-1):.2f}s)">{"".join(snake)}</g>')
    return pos((0, rows - 1))[1] + size


# --- section ---
def draw(c, total, year, days, L):
    today = max(year)
    now, best = streaks(days, today)
    svg = Svg(L.w)
    svg.lead = 1.1
    svg.heading(L, c["title"])
    stats = [(total, c["total_label"], ""), (now[0], c["current_label"], span(now, today)), (best[0], c["longest_label"], span(best, today))]
    mid = L.w / 2
    if L.mobile:
        spots, bottom = [(mid, 106, L.inner), (L.x + L.inner / 4, 186, L.inner / 2 - 12), (mid + L.inner / 4, 186, L.inner / 2 - 12)], 236
        svg.line(L.x, 144, L.inner, .2)
        svg.add(f'<rect x="{n(mid)}" y="156" width="1" height="72" fill="{T.RULE}"/>')
    else:
        third, bottom = L.inner / 3, 160
        spots = [(L.x + third * (i + .5), 112, third - 20) for i in range(3)]
        for i in (1, 2):
            svg.add(f'<rect x="{n(L.x + third * i)}" y="74" width="1" height="84" fill="{T.RULE}"/>')
    for i, ((cx, base, w), (num, label, when)) in enumerate(zip(spots, stats)):
        s = f"{num:,}"
        svg.slide(cx - width(s, "display", 46) / 2, base, s, "display", 46, T.BLUE, -1, .9, .1 + i * .1)
        svg.text(cx, base + 23, label, "head", fit(label, "head", 14.5, w), T.WHITE, "middle")
        if when:
            svg.text(cx, base + 43, when, "body", fit(when, "body", 13.5, w), T.MUTED, "middle")
    svg.h = int(draw_calendar(svg, year, L.x, bottom + 26, L.inner, 27 if L.mobile else 54)) + 28
    svg.panel(enter=(70, 0, 0))
    alt = (f'{c["title"]}. {c["total_label"]}: {total:,}. {c["current_label"]}: {now[0]:,} ({span(now, today)}). '
           f'{c["longest_label"]}: {best[0]:,} ({span(best, today)}).')
    return svg, alt


def main(args, c):
    if not args:
        raise BuildError("say which folder to write to")
    if "--public" in args:
        total, year, days = fetch_public(c["username"])
    else:
        total, year, days = fetch(c["username"], os.environ["GITHUB_TOKEN"])
    validate(total, year)
    done = {}
    for L in T.LAYOUTS:
        svg, alt = draw(c, total, year, days, L)
        done["contributions.svg" if L.name == "desktop" else f"contributions-{L.name}.svg"] = svg.render(alt)
    out = Path(args[0])
    out.mkdir(parents=True, exist_ok=True)
    for name, s in done.items():
        (out / name).write_text(s, encoding="utf-8", newline="\n")
    print(alt)
