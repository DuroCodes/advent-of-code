import math
from itertools import combinations
from pathlib import Path

import numpy as np
from manim import (
    PI,
    UP,
    Arc,
    Arrow,
    Circle,
    Create,
    FadeIn,
    FadeOut,
    Line,
    Polygon,
    Rotate,
    Scene,
    Transform,
    VGroup,
    config,
)
from manim import rate_functions as rf

from theme import BAND_BOTTOM, BAND_TOP, COLORS, MUTED, NOTE_Y, TRACK, chime, frame, pace, text

FULL_INPUT = Path(__file__).resolve().parents[2] / "2026" / "input" / "day3.txt"
CROP = 50
_lines = FULL_INPUT.read_text().splitlines()
INPUT = "\n".join(line[:CROP] for line in _lines[:CROP])


def parse(raw):
    lines = raw.splitlines()
    have = {(r, c) for r, line in enumerate(lines) for c, ch in enumerate(line) if ch == "#"}

    return len(lines), len(lines[0]), have


def aligned(have, limit):
    found = []

    for r, c in sorted(have):
        for side in range(1, limit):
            corners = [(r, c), (r, c + side), (r + side, c + side), (r + side, c)]

            if all(spot in have for spot in corners):
                found.append((side, corners))

    return sorted(found)


def all_squares(have):
    found: dict[
        frozenset[tuple[int, int]],
        tuple[int, tuple[int, int], tuple[int, int], tuple[int, int], tuple[int, int]],
    ] = {}

    for a, b in combinations(sorted(have), 2):
        dr, dc = b[0] - a[0], b[1] - a[1]

        for pr, pc in ((-dc, dr), (dc, -dr)):
            c = (a[0] + pr, a[1] + pc)
            d = (b[0] + pr, b[1] + pc)

            if c not in have or d not in have or len({a, b, c, d}) < 4:
                continue

            key = frozenset((a, b, c, d))
            span = dr * dr + dc * dc

            # keep the side that starts at the top-most corner
            if key not in found or a < found[key][1]:
                found[key] = (span, a, b, c, d)

    return sorted(found.values(), key=lambda item: (item[0], item[1], item[2]))


def stroke_for(span):
    if span >= 20:
        return COLORS["y"]

    if span >= 10:
        return COLORS["o"]

    return COLORS["b"]


def mark_px(cell):
    # manim multiplies this by 0.01 of the frame before cairo draws it
    return max(cell * 16, 0.5)


def shade(values):
    if not values:
        return lambda value: COLORS["b"]

    ordered = sorted(values)
    lo = ordered[len(ordered) // 3]
    hi = ordered[(2 * len(ordered)) // 3]

    def paint(value):
        if value >= hi and hi != lo:
            return COLORS["y"]

        if value >= lo and hi != lo:
            return COLORS["o"]

        return COLORS["b"]

    return paint


def fit_cell(rows, cols):
    avail_w = config.frame_width - 1.35
    avail_h = BAND_TOP - BAND_BOTTOM - 0.62

    return min(avail_w / (cols - 1), avail_h / (rows - 1))


def place(rows, cols, cell):
    width = (cols - 1) * cell
    height = (rows - 1) * cell
    mid_y = (BAND_TOP + BAND_BOTTOM) / 2 + 0.08

    return cell, -width / 2, mid_y + height / 2


def pt(origin, spot):
    cell, ox, oy = origin
    r, c = spot

    return np.array([ox + c * cell, oy - r * cell, 0.0])


def ground(rows, cols, origin):
    cell = origin[0]
    dots = VGroup()

    for r in range(rows):
        for c in range(cols):
            dot = Circle(radius=cell * 0.065, fill_color=TRACK, fill_opacity=1, stroke_width=0)
            dot.move_to(pt(origin, (r, c)))
            dots.add(dot)

    return dots


def plant(have, origin):
    cell = origin[0]
    glyph = text("#", 20, COLORS["g"])
    glyph.height = cell * 0.72

    if glyph.width > cell * 0.85:
        glyph.width = cell * 0.85

    marks = {}

    for spot in sorted(have):
        tree = glyph.copy()
        tree.move_to(pt(origin, spot))
        tree.set_z_index(4)
        tree.home_height = tree.height  # pyright: ignore[reportAttributeAccessIssue]
        marks[spot] = tree

    return marks


def ring(origin, corners, color, width, opacity=0.12, stroke_opacity=1):
    poly = Polygon(*[pt(origin, spot) for spot in corners])
    poly.set_stroke(color, width=width, opacity=stroke_opacity)
    poly.set_fill(color, opacity=opacity)
    poly.set_z_index(2)

    return poly


def count_to(counter, n):
    shown = text(str(n), counter._font_size, weight="MEDIUM")
    shown.move_to((0.0, -2.4, 0.0))

    return Transform(counter, shown, rate_func=rf.ease_out_cubic)


def pulse(marks, spots):
    return [marks[spot].animate(rate_func=rf.there_and_back).scale(1.08) for spot in spots]


def settle(marks, spots):
    for spot in spots:
        marks[spot].height = marks[spot].home_height


def timing(i, n):
    run = pace(i, n, 0.85, 0.4)

    if i == n - 1:
        return max(run, 0.9)

    return run


def right_angle(p, toward_b, toward_c, inset):
    ub = toward_b - p
    uc = toward_c - p
    ub = ub / np.linalg.norm(ub)
    uc = uc / np.linalg.norm(uc)
    elbow = p + (ub + uc) * inset
    mark = VGroup(Line(p + ub * inset, elbow), Line(p + uc * inset, elbow))
    mark.set_stroke(COLORS["y"], width=3.5)
    mark.set_z_index(6)

    return mark


def straight_squares(scene, origin, marks, counter, have, limit):
    polys = []
    squares = aligned(have, limit)
    width = mark_px(origin[0])

    for i, (side, corners) in enumerate(squares):
        color = COLORS["y"] if side > 2 else COLORS["b"]
        poly = ring(origin, corners, color, width)
        run = timing(i, len(squares))
        chime(scene, side, 1, 4, 50)
        scene.play(
            *pulse(marks, corners),
            Create(poly, rate_func=rf.ease_out_cubic),
            count_to(counter, i + 1),
            run_time=run,
        )
        settle(marks, corners)
        scene.bring_to_front(*marks.values())
        polys.append(poly)

    return polys


def more_squares(scene, origin, marks, counter, pending, start):
    polys = []

    width = mark_px(origin[0])

    for i, (span, a, b, c, d) in enumerate(pending):
        color = stroke_for(span)
        corners = [a, b, d, c]
        poly = ring(origin, corners, color, width, 0.08)
        run = pace(i, len(pending), 0.55, 0.32)

        if i == len(pending) - 1:
            run = max(run, 0.8)

        chime(scene, span, 5, 20, 45)
        scene.play(
            *pulse(marks, corners),
            Create(poly, rate_func=rf.ease_out_cubic),
            count_to(counter, start + i),
            run_time=run,
        )
        settle(marks, corners)
        scene.bring_to_front(*marks.values())
        polys.append(poly)

    return polys


def quarter_turn(scene, origin, marks, counter, square):
    cell = origin[0]
    span, a, b, c, d = square
    p_a, p_b, p_c, p_d = (pt(origin, spot) for spot in (a, b, c, d))
    side = Line(p_a, p_b, color=COLORS["o"], stroke_width=5)
    side.set_z_index(3)
    arrow = Arrow(
        p_a,
        p_b,
        buff=0,
        color=COLORS["b"],
        stroke_width=5,
        max_tip_length_to_length_ratio=0.12,
    )
    arrow.set_z_index(5)
    vec = p_b - p_a
    landed = p_c - p_a
    # positive cross product means the landing is a left turn
    turn = PI / 2 if vec[0] * landed[1] - vec[1] * landed[0] > 0 else -PI / 2
    arc = Arc(
        radius=np.linalg.norm(vec),
        start_angle=math.atan2(vec[1], vec[0]),
        angle=turn,
        arc_center=p_a,
        color=COLORS["b"],
        stroke_width=2.5,
    )
    arc.set_stroke(opacity=0.75)
    arc.set_z_index(3)
    copy = Line(p_b, p_d, color=COLORS["b"], stroke_width=5)
    copy.set_z_index(3)
    elbow = right_angle(p_a, p_b, p_c, cell * 0.34)
    color = stroke_for(span)
    width = mark_px(cell)
    poly = ring(origin, [a, b, d, c], color, width, 0.08)

    scene.play(
        marks[a].animate.set_fill(COLORS["o"]),
        marks[b].animate.set_fill(COLORS["o"]),
        Create(side),
        run_time=0.7,
        rate_func=rf.ease_out_cubic,
    )
    scene.play(FadeIn(arrow), run_time=0.15)
    scene.play(
        Rotate(arrow, angle=turn, about_point=p_a, rate_func=rf.ease_in_out_cubic),
        Create(arc, rate_func=rf.ease_in_out_cubic),
        run_time=1.2,
    )
    scene.play(
        FadeIn(elbow),
        marks[c].animate.set_fill(COLORS["b"]),
        run_time=0.35,
    )
    scene.play(
        Create(copy),
        marks[d].animate.set_fill(COLORS["b"]),
        run_time=0.55,
        rate_func=rf.ease_out_cubic,
    )
    chime(scene, span, 5, 20, 70)
    scene.play(
        FadeOut(side),
        FadeOut(arrow),
        FadeOut(arc),
        FadeOut(copy),
        FadeOut(elbow),
        Create(poly),
        *[marks[spot].animate.set_fill(COLORS["g"]) for spot in (a, b, c, d)],
        count_to(counter, 1),
        run_time=0.7,
        rate_func=rf.ease_out_cubic,
    )
    scene.bring_to_front(*marks.values())

    return poly


def reveal(scene, counter, items, start):
    if not items:
        return

    pitches = [pitch for _, pitch in items]
    lo, hi = min(pitches), max(pitches)
    batch = 1 if len(items) <= 40 else math.ceil(len(items) / 40)
    steps = math.ceil(len(items) / batch)
    shown = start

    for i in range(steps):
        chunk = items[i * batch : (i + 1) * batch]
        shown += len(chunk)
        run = pace(i, steps, 0.48, 0.2)

        chime(scene, chunk[-1][1], lo, hi, 36)
        scene.play(
            *[FadeIn(mob) for mob, _ in chunk],
            count_to(counter, shown),
            run_time=run,
            rate_func=rf.ease_out_cubic,
        )


def close_up(scene, origin, marks, counter, caption, note, have, rows, cols):
    polys = straight_squares(scene, origin, marks, counter, have, max(rows, cols))
    scene.wait(1.0)

    found = all_squares(have)

    if not found:
        scene.wait(1.2)
        return

    rule = text("any angle", 18, MUTED).move_to(note)
    nxt = text("part 2", caption.font_size, MUTED).move_to(caption)
    zero = text("0", counter.font_size, weight="MEDIUM").move_to(counter)
    reset = [Transform(counter, zero), Transform(caption, nxt), Transform(note, rule)]

    if polys:
        reset.insert(0, FadeOut(*polys))

    scene.play(*reset, run_time=0.5)
    quarter_turn(scene, origin, marks, counter, found[0])

    if len(found) > 1:
        more_squares(scene, origin, marks, counter, found[1:], 2)

    scene.wait(1.5)


class Day(Scene):
    def construct(self):
        rows, cols, have = parse(INPUT)
        cell = fit_cell(rows, cols)
        origin = place(rows, cols, cell)
        width = mark_px(cell)
        marks = plant(have, origin)
        small = max(rows, cols) <= 24

        header, counter, caption = frame("Day 3", "Foggy Forest")
        note = text("straight", 18, MUTED).move_to((0.0, NOTE_Y, 0.0))
        trees = VGroup(*marks.values())
        field = [FadeIn(ground(rows, cols, origin)), FadeIn(trees)] if small else [FadeIn(trees)]

        self.play(FadeIn(header, shift=0.1 * UP), run_time=0.55, rate_func=rf.ease_out_cubic)
        self.play(
            *field,
            FadeIn(counter),
            FadeIn(caption),
            FadeIn(note),
            run_time=0.8,
        )

        if small:
            close_up(self, origin, marks, counter, caption, note, have, rows, cols)
            return

        straight = aligned(have, max(rows, cols))
        turned = all_squares(have)
        known = {frozenset(corners) for _, corners in straight}
        extra = [item for item in turned if frozenset(item[1:]) not in known]
        paint = shade([side for side, _ in straight])
        part1 = [(ring(origin, corners, paint(side), width, 0), side) for side, corners in straight]
        reveal(self, counter, part1, 0)
        self.bring_to_front(*marks.values())
        self.wait(1.1)

        rule = text("any angle", 18, MUTED).move_to(note)
        nxt = text("part 2", caption.font_size, MUTED).move_to(caption)
        self.play(
            *[poly.animate.set_stroke(opacity=0.35) for poly, _ in part1],
            Transform(note, rule),
            Transform(caption, nxt),
            run_time=0.45,
        )

        paint2 = shade([span for span, *_ in extra])
        part2 = []

        for span, a, b, c, d in extra:
            poly = ring(origin, [a, b, d, c], paint2(span), width, 0)
            poly.set_z_index(3)
            part2.append((poly, span))

        reveal(self, counter, part2, len(part1))
        self.bring_to_front(*marks.values())
        self.wait(1.6)
