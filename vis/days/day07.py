from collections import defaultdict
from fractions import Fraction
from pathlib import Path

import numpy as np
from manim import (
    UP,
    Circle,
    Create,
    Dot,
    FadeIn,
    FadeOut,
    Line,
    Scene,
    VGroup,
    Transform,
    ManimColor,
    config,
    interpolate_color,
)
from manim import rate_functions as rf

from theme import (
    BAND_BOTTOM,
    BAND_TOP,
    COLORS,
    GREEN,
    INK,
    MUTED,
    NOTE_Y,
    chime,
    fit,
    frame,
    text,
)

INPUT = Path(__file__).resolve().parents[2] / "2026" / "input" / "day7.txt"
MID = (BAND_TOP + BAND_BOTTOM) / 2
DOT = 0.014
GROW = 2.8


def frames(n):
    return n / config.frame_rate


def parse(raw):
    defs = defaultdict(list)

    for line in raw.splitlines():
        name, rest = line.split(" is ", 1)
        defs[name].append(rest)

    return defs


def parents(rest):
    if rest.startswith("at "):
        return []

    if rest.startswith("between "):
        a, b = rest[len("between ") :].split(" and ")

        return [a, b]

    return [rest.split(" from ")[1]]


def result(rest, kids, coord):
    if rest.startswith("at "):
        x, y = rest[3:].split(",")

        return int(x), int(y)

    if rest.startswith("between "):
        ax, ay = coord[kids[0]]
        bx, by = coord[kids[1]]

        return (ax + bx) // 2, (ay + by) // 2

    dx, dy = rest.split(" from ")[0].split(",")
    x, y = coord[kids[0]]

    return x + int(dx), y + int(dy)


def chain(defs):
    kids = {}
    coord: dict[str, tuple[int, int]] = {}

    def visit(name):
        if name in kids:
            return

        rest = defs[name][0]
        kids[name] = parents(rest)

        for kid in kids[name]:
            visit(kid)

        coord[name] = result(rest, kids[name], coord)

    visit("SHOVEL")
    rank: dict[str, int] = {}

    def depth(name):
        if name in rank:
            return rank[name]

        below = kids[name]
        rank[name] = 0 if not below else 1 + max(depth(kid) for kid in below)

        return rank[name]

    depth("SHOVEL")

    return kids, coord, rank


def waves(kids, rank):
    levels = defaultdict(list)

    for name, level in rank.items():
        if kids[name]:
            levels[level].append(name)

    ordered = [levels[level] for level in range(1, max(rank.values()) + 1) if levels[level]]
    prev = 0
    groups = []

    for cut in (2, 5, 10, 16, len(ordered)):
        cut = min(cut, len(ordered))

        if cut <= prev:
            continue

        groups.append([name for level in ordered[prev:cut] for name in level])
        prev = cut

    return groups


def solved(defs):
    names = set(defs)
    subst: dict[str, tuple[Fraction, dict[str, Fraction]]] = {}

    def apply(expr):
        const, terms = expr
        terms = dict(terms)

        while True:
            hit = [key for key in terms if key in subst]

            if not hit:
                return (const, {key: coef for key, coef in terms.items() if coef})

            for key in hit:
                coef = terms.pop(key)
                sc, st = subst[key]
                const += coef * sc

                for other, value in st.items():
                    terms[other] = terms.get(other, 0) + coef * value

    def pin(expr):
        const, terms = apply(expr)

        if not terms:
            assert const == 0

            return

        name = min(terms)
        coef = terms[name]
        rest = {key: value for key, value in terms.items() if key != name}
        subst[name] = (-const / coef, {key: -value / coef for key, value in rest.items()})

        for key in list(subst):
            if key == name:
                continue

            sc, st = subst[key]

            if name in st:
                subst[key] = apply((sc, dict(st)))

    def var(name):
        return (Fraction(0), {name: Fraction(1)})

    def lit(n):
        return (Fraction(n), {})

    def add(a, b, scale=1):
        const = a[0] + b[0] * scale
        terms = dict(a[1])

        for key, value in b[1].items():
            terms[key] = terms.get(key, 0) + value * scale

        return (const, terms)

    for name, hints in defs.items():
        for rest in hints:
            if rest.startswith("at "):
                x, y = rest[3:].split(",")
                ex, ey = lit(int(x)), lit(int(y))
            elif rest.startswith("between "):
                a, b = rest[len("between ") :].split(" and ")
                names.update((a, b))
                half = Fraction(1, 2)
                ex = add(var(a + "x"), var(b + "x"))
                ey = add(var(a + "y"), var(b + "y"))
                ex = (ex[0] * half, {key: value * half for key, value in ex[1].items()})
                ey = (ey[0] * half, {key: value * half for key, value in ey[1].items()})
            else:
                delta, src = rest.split(" from ")
                x, y = delta.split(",")
                names.add(src)
                ex, ey = add(var(src + "x"), lit(int(x))), add(var(src + "y"), lit(int(y)))

            pin(add(var(name + "x"), ex, -1))
            pin(add(var(name + "y"), ey, -1))

    found = {}

    for name in names:
        ex, ey = apply(var(name + "x")), apply(var(name + "y"))

        if ex[1] or ey[1] or ex[0].denominator != 1 or ey[0].denominator != 1:
            continue

        found[name] = (int(ex[0]), int(ey[0]))

    return found


def screen(points):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    span_x = max(xs) - min(xs)
    span_y = max(ys) - min(ys)
    avail_w = config.frame_width - 0.5
    avail_h = BAND_TOP - BAND_BOTTOM - 0.2
    scale = min(avail_w / span_x, avail_h / span_y)
    cx = (min(xs) + max(xs)) / 2
    cy = (min(ys) + max(ys)) / 2

    def pt(x, y):
        return np.array([(x - cx) * scale, (y - cy) * scale + MID, 0.0])

    return pt


def travel(dots, focus, mapping, grow):
    anims = []

    for xy, mob in dots.items():
        if xy in focus:
            anims.append(mob.animate.move_to(mapping(*xy)).scale(grow).set_opacity(1))
        else:
            anims.append(mob.animate.set_opacity(0))

    return anims


CREAM = ManimColor(INK)
GOAL = ManimColor(GREEN)


def glow(t):
    return interpolate_color(CREAM, GOAL, t**0.6)


def link(far, near, t_far, t_near):
    line = Line(far, near)
    start, end = glow(t_far), glow(t_near)
    line.set_sheen_direction(near - far)
    line.set_stroke(color=end, width=1.4 + 1.2 * t_near)
    line.stroke_rgbas = np.array([start.to_rgba(), end.to_rgba()])
    line.set_z_index(1)

    return line


def reading(counter, body, size, where):
    shown = text(body, size, weight="MEDIUM")
    fit(shown, config.frame_width - 0.55)
    shown.move_to(where)

    return Transform(counter, shown)


MARK = COLORS["y"]


def say(body):
    shown = text(body, 18, MUTED)
    fit(shown, config.frame_width - 0.6)
    shown.move_to((0.0, NOTE_Y, 0.0))

    return shown


def pin(dot):
    ring = Circle(radius=0.16, color=MARK, stroke_width=3.2)
    ring.set_fill(opacity=0)
    ring.move_to(dot.get_center())
    ring.set_z_index(3)

    return ring


class Day(Scene):
    def construct(self):
        defs = parse(INPUT.read_text())
        kids, coord, rank = chain(defs)
        found = solved(defs)
        places = list(set(found.values()))
        wide = screen(places)
        upper_xy = set(coord.values())
        upper = screen(list(upper_xy))
        seeds = [found[name] for name in ("X", "WJB", "SGVMND", "PCPGM", "BPHQQB", "FDKC")]
        pad = 650
        minx = min(p[0] for p in seeds) - pad
        maxx = max(p[0] for p in seeds) + pad
        miny = min(p[1] for p in seeds) - pad
        maxy = max(p[1] for p in seeds) + pad
        near = [xy for xy in places if minx <= xy[0] <= maxx and miny <= xy[1] <= maxy]
        tight = screen(near)
        near_xy = set(near)
        header, counter, caption = frame("Day 7", "Lava Flows")
        size = counter.font_size
        where = counter.get_center()
        dots = {}

        for xy in places:
            mob = Dot(wide(*xy), radius=DOT, color=INK)
            mob.set_z_index(2)
            dots[xy] = mob

        cloud = VGroup(*dots.values())
        self.play(
            FadeIn(header, shift=0.1 * UP),
            FadeIn(caption),
            FadeIn(counter),
            run_time=frames(12),
            rate_func=rf.ease_out_cubic,
        )
        note = say("following hints")
        chime(self, 0, 0, 1, 28)
        self.play(FadeIn(cloud), run_time=frames(14), rate_func=rf.ease_out_cubic)
        self.wait(0.5)

        chime(self, 1, 0, 1, 36)
        self.play(
            FadeIn(note),
            *travel(dots, upper_xy, upper, GROW),
            run_time=frames(36),
            rate_func=rf.ease_in_out_cubic,
        )

        drawn = []
        top = max(rank.values())

        for i, group in enumerate(waves(kids, rank)):
            fresh = []
            lit: dict[tuple[int, int], float] = {}
            landing = "SHOVEL" in group

            for name in group:
                near = rank[name] / top
                lit[coord[name]] = max(lit.get(coord[name], 0), near)

                for kid in kids[name]:
                    far = rank[kid] / top
                    lit[coord[kid]] = max(lit.get(coord[kid], 0), far)
                    fresh.append(
                        link(
                            dots[coord[kid]].get_center(),
                            dots[coord[name]].get_center(),
                            far,
                            near,
                        )
                    )

            drawn.extend(fresh)
            chime(self, i, 0, 4, 18)
            self.play(
                *[Create(line) for line in fresh],
                *[dots[xy].animate.set_color(glow(t)) for xy, t in lit.items()],
                run_time=frames(36 if landing else 30),
            )

        shovel = dots[coord["SHOVEL"]]
        sx, sy = coord["SHOVEL"]
        ring = pin(shovel)
        shovel.set_z_index(4)
        self.bring_to_front(shovel)
        chime(self, 1, 0, 1, 70)
        self.play(
            shovel.animate.set_color(MARK).scale(2.1),
            FadeIn(ring),
            Transform(note, say("SHOVEL found")),
            reading(counter, f"{sx},{sy}", size, where),
            run_time=frames(20),
            rate_func=rf.ease_out_cubic,
        )
        self.wait(1.0)

        nxt = text("part 2", caption.font_size, MUTED).move_to(caption)
        self.play(
            FadeOut(ring),
            *[line.animate.set_opacity(0) for line in drawn],
            Transform(caption, nxt),
            Transform(note, say("following hints")),
            *travel(dots, near_xy, tight, GROW),
            run_time=frames(36),
            rate_func=rf.ease_in_out_cubic,
        )
        self.remove(*drawn)

        heat = {"FDKC": 0.0, "PCPGM": 0.2, "BPHQQB": 0.45, "SGVMND": 0.7, "WJB": 0.7, "X": 1.0}
        outer = (("FDKC", "BPHQQB"), ("PCPGM", "SGVMND"), ("BPHQQB", "SGVMND"))
        inner = (("SGVMND", "X"), ("WJB", "X"))

        for i, pairs in enumerate((outer, inner)):
            fresh = []
            lit = {}

            for a, b in pairs:
                far_name, near_name = (a, b) if heat[a] <= heat[b] else (b, a)
                lit[found[far_name]] = heat[far_name]
                lit[found[near_name]] = heat[near_name]
                fresh.append(
                    link(
                        dots[found[far_name]].get_center(),
                        dots[found[near_name]].get_center(),
                        heat[far_name],
                        heat[near_name],
                    )
                )

            chime(self, i, 0, 1, 22)
            self.play(
                *[Create(line) for line in fresh],
                *[dots[xy].animate.set_color(glow(t)) for xy, t in lit.items()],
                run_time=frames(34 if i else 26),
            )

        spot = dots[found["X"]]
        xx, yy = found["X"]
        xring = pin(spot)
        spot.set_z_index(4)
        self.bring_to_front(spot)
        chime(self, 1, 0, 1, 70)
        self.play(
            spot.animate.set_color(MARK).scale(2.1),
            FadeIn(xring),
            Transform(note, say("X found")),
            reading(counter, f"{xx},{yy}", size, where),
            run_time=frames(20),
            rate_func=rf.ease_out_cubic,
        )
        self.wait(1.7)
