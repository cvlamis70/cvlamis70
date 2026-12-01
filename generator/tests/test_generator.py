"""python -m unittest discover -s generator/tests -t ."""
import datetime as dt
import random
import re
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

from generator import ROOT, BuildError, build, contributions as C
from generator.text import plain, width, wrap
from generator.theme import LAYOUTS


def luminance(c):
    v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def year(counts=lambda i: 0, end="2026-12-01"):
    last = dt.date.fromisoformat(end)
    return {str(last - dt.timedelta(days=i)): (counts(i), min(4, counts(i))) for i in range(366)}


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = build.make()
        cls.svgs = {p.name: s for p, s in cls.files.items() if p.suffix == ".svg"}

    def test_images_are_safe_and_small(self):
        for name, s in self.svgs.items():
            with self.subTest(name):
                root = ET.fromstring(s)
                self.assertNotRegex(s, r"<script|<foreignObject|\son\w+=|@import|url\(['\"]?http")
                refs = re.findall(r'href="([^"]*)"', s)
                self.assertTrue(all(r.startswith(("#", "data:image/")) for r in refs))
                ids = [e.get("id") for e in root.iter() if e.get("id")]
                self.assertEqual(len(ids), len(set(ids)))
                used = {r[1:] for r in refs if r[0] == "#"} | set(re.findall(r"url\(#([\w-]+)\)", s))
                self.assertLessEqual(used, set(ids))
                self.assertLess(len(s.encode()), (400 if "banner" in name else 300) * 1024)

    def test_reduced_motion(self):
        for name, s in self.svgs.items():
            if "animation" in s:
                self.assertIn("prefers-reduced-motion:reduce", s, name)

    def test_text_stays_inside(self):
        for layout in LAYOUTS:
            for p in build.panels(ROOT / "content", layout):
                for left, right, text in p.svg.boxes if p.svg else []:
                    self.assertGreaterEqual(left, 0, (p.name, text))
                    self.assertLessEqual(right, p.svg.w, (p.name, text))

    def test_images_keep_their_shape(self):
        pages = [(L, build.panels(ROOT / "content", L)) for L in LAYOUTS]
        for L, ps in pages:
            self.assertEqual([p.width for p in ps], [p.width for p in pages[0][1]])
            for p in ps:
                if p.svg:
                    self.assertAlmostEqual(p.svg.w / L.w, float(p.width[:-1]) / 100, 3, p.name)

    def test_readme_is_short_and_has_no_gaps(self):
        md = self.files[ROOT / "README.md"]
        self.assertLess(len(md), 4500)
        self.assertNotIn("\n\n", md)  # a blank line would end the HTML block
        rows = [r for r in md.splitlines() if "<img" in r]
        for r in rows:
            self.assertNotRegex(r, r">\s+<")
            self.assertAlmostEqual(sum(float(w) for w in re.findall(r'width="([\d.]+)%"', r)), 100, 0)
        for f in re.findall(r'"cards/([^"]+)"', md):
            self.assertIn(f, self.svgs)

    def test_same_input_same_output(self):
        self.assertEqual(self.files, build.make())

    def test_contrast(self):
        from generator import theme as T
        for fg in (T.TEXT, T.MUTED, T.BLUE):
            for bg in (T.BG, T.PANEL, T.CHIP):
                a, b = sorted((luminance(fg), luminance(bg)))
                self.assertGreater((b + .05) / (a + .05), 4.5, (fg, bg))


class Text(unittest.TestCase):
    def test_wrap_keeps_every_word_and_fits(self):
        s = "Trained a **Vision Transformer**, then (**twice**) again on many more images."
        lines = wrap(s, "body", 17, 160)
        self.assertEqual("".join(t for line in lines for _, t, _ in line), plain(s).replace(" ", ""))
        for line in lines:
            x, t, e = line[-1]
            self.assertLessEqual(x + width(t, "bold" if e else "body", 17), 160.01)

    def test_problems_are_reported(self):
        for s, w in (("**open", 200), ("incomprehensibilities", 30), ("snow ☃", 200)):
            with self.assertRaises(BuildError):
                for line in wrap(s, "body", 17, w):
                    for _, t, _ in line:
                        width(t, "body", 17)


class Order(unittest.TestCase):
    def test_projects_sort_by_number(self):
        names = ["10-j.toml", "new.toml", "2-b.toml", "1-a.toml", "9-i.toml"]
        self.assertEqual([p.name for p in sorted(map(Path, names), key=build.number)],
                         ["1-a.toml", "2-b.toml", "9-i.toml", "10-j.toml", "new.toml"])


class BadContent(unittest.TestCase):
    def trial(self, file, change):
        with tempfile.TemporaryDirectory() as d:
            copy = Path(d) / "content"
            shutil.copytree(ROOT / "content", copy)
            p = copy / file
            p.write_text(change(p.read_text(encoding="utf-8")), encoding="utf-8")
            with self.assertRaises(BuildError) as e:
                build.make(copy)
            return str(e.exception)

    def test_messages_name_the_file(self):
        cases = [
            ("projects/3-bloglet.toml", lambda s: s.replace("title =", "titel ="), '"title" is missing'),
            ("projects/3-bloglet.toml", lambda s: s.replace("https://github", "javascript:github"), "url must start"),
            ("stack.toml", lambda s: s.replace('logo = "git"', 'logo = "nope"'), "logo not found"),
            ("about.toml", lambda s: s + "\n= oops", ""),
            ("page.toml", lambda s: s + '\n[[sections]]\nsection = "nope"\n', "no section"),
            ("profile.toml", lambda s: s.replace("photo.jpg", "nope.jpg"), "photo not found"),
        ]
        for file, change, words in cases:
            with self.subTest(file=file, words=words):
                msg = self.trial(file, change)
                self.assertIn(f"content/{file.split('/')[0]}", msg)
                self.assertIn(words, msg)


class Streaks(unittest.TestCase):
    def test_empty_today_keeps_streak(self):
        days = {"2026-11-28": 0, "2026-11-29": 1, "2026-11-30": 2, "2026-12-01": 0}
        self.assertEqual(C.streaks(days, "2026-12-01")[0], (2, "2026-11-29", "2026-11-30"))

    def test_missed_yesterday_ends_streak(self):
        days = {"2026-11-29": 1, "2026-11-30": 0, "2026-12-01": 0}
        now, best = C.streaks(days, "2026-12-01")
        self.assertEqual((now[0], best[0]), (0, 1))

    def test_across_new_year(self):
        now, _ = C.streaks({"2025-12-31": 1, "2026-01-01": 1, "2026-01-02": 0}, "2026-01-02")
        self.assertEqual(now[0], 2)
        self.assertEqual(C.span(now, "2026-01-02"), "Dec 31, 2025 – Jan 1")

    def test_no_contributions(self):
        self.assertEqual([r[0] for r in C.streaks({"2026-12-01": 0}, "2026-12-01")], [0, 0])

    def test_bad_data_is_refused(self):
        for total, days in ((5, year()), (0, {"2026-12-01": (0, 0)})):
            with self.assertRaises(BuildError):
                C.validate(total, days)
        C.validate(0, year())


class PublicData(unittest.TestCase):
    def test_asks_for_fresh_data(self):
        seen = []

        def reply(url, data, headers):
            seen.append(headers)
            return {"total": {"lastYear": 3}, "contributions": [{"date": "2026-12-01", "count": 3, "level": 1}]}
        with mock.patch.object(C, "get", reply):
            self.assertEqual(C.fetch_public("someone")[0], 3)
        self.assertEqual([h["Cache-Control"] for h in seen], ["no-cache"] * 2)


class Snake(unittest.TestCase):
    def check(self, days, weeks):
        at = C.place(days, weeks)
        food = [at[d] for d, (c, _) in days.items() if c]
        path = C.route(food, max(c for c, _ in at.values()) + 1, max(r for _, r in at.values()) + 1)
        self.assertLessEqual(set(food), set(path))
        self.assertEqual(path[0], path[-1])
        for a, b in zip(path, path[1:]):
            self.assertEqual(abs(a[0] - b[0]) + abs(a[1] - b[1]), 1)
        for i in range(len(path)):
            body = path[max(0, i - C.LENGTH + 1):i + 1]
            self.assertEqual(len(body), len(set(body)), "the snake crossed itself")

    def test_routes(self):
        rnd = random.Random(3)
        for weeks in (54, 27):
            self.assertEqual(C.route([], 53, 7), [(-1, 0)])
            self.check(year(lambda i: 1), weeks)
            self.check(year(lambda i: int(i == 200)), weeks)
            for _ in range(5):
                marks = [rnd.randrange(5) if rnd.random() < .5 else 0 for _ in range(366)]
                self.check(year(lambda i: marks[i]), weeks)

    def test_every_end_day_draws(self):
        content = build.load(ROOT / "content" / "contributions.toml")
        for end in ("2026-11-29", "2026-12-05", "2027-01-01", "2028-02-29"):
            days = year(lambda i: int(i % 9 == 0), end)
            for L in LAYOUTS:
                svg, _ = C.draw(content, 41, days, {d: c for d, (c, _) in days.items()}, L)
                ET.fromstring(svg.render())
                self.assertEqual([b for b in svg.boxes if b[0] < 0 or b[1] > L.w], [])


if __name__ == "__main__":
    unittest.main()
