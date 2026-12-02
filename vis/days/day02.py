import numpy as np
from manim import (
    PI,
    TAU,
    UP,
    Arc,
    Circle,
    Create,
    FadeIn,
    FadeOut,
    GrowFromCenter,
    Text,
    LaggedStart,
    MoveAlongPath,
    Scene,
    Transform,
    VGroup,
)
from manim import rate_functions as rf

from theme import COLORS, INK, MUTED, NOTE_Y, TRACK, frame, pace, text, tone

WHEEL = "roygbv"
PART1 = "obbvb"
PART2 = "rybryb"
PITCH = 0.42
ROW_Y = -1.22


def step(src, dst):
    return (dst + 5 - src) % 6 + 1


def picks(program):
    counts = [program.count(ch) for ch in WHEEL]
    color = 0
    total = 0
    chosen = []

    for _ in program:
        dst = max((i for i in range(6) if counts[i]), key=lambda i: step(color, i))
        dist = step(color, dst)
        counts[dst] -= 1
        total += dist
        color = dst
        chosen.append((dst, dist, total))

    return chosen


def spot(index, radius, center):
    angle = PI / 2 - index * TAU / 6

    return center + radius * np.array([np.cos(angle), np.sin(angle), 0.0])


def xs(order: list[int]) -> dict[int, float]:
    width = (len(order) - 1) * PITCH
    left = -width / 2

    return {idx: left + i * PITCH for i, idx in enumerate(order)}


def fan(scene: Scene, word: Text) -> None:
    opened = xs(list(range(len(word))))
    scene.play(
        *[word[i].animate.set_x(opened[i]) for i in opened],
        run_time=0.45,
        rate_func=rf.ease_out_cubic,
    )


def stage(scene, header, counter, caption):
    bead = 0.15
    radius = 0.92
    center = np.array([0.0, 0.4, 0.0])
    dial = Circle(radius=radius, color=TRACK, stroke_width=2).move_to(center)
    halo = Circle(radius=radius + 0.2, color=TRACK, stroke_width=1.25).move_to(center)
    halo.set_stroke(opacity=0.4)
    dial.set_z_index(0)
    halo.set_z_index(-1)
    beads = VGroup()

    for ch in WHEEL:
        disc = Circle(radius=bead, fill_color=COLORS[ch], fill_opacity=1, stroke_width=0)
        glyph = text(ch, 18, "#1A1612", weight="BOLD")
        beads.add(VGroup(disc, glyph))

    for i, bead_mob in enumerate(beads):
        bead_mob.move_to(spot(i, radius, center))
        bead_mob.set_z_index(4, family=True)

    robot = Circle(
        radius=bead * 0.62,
        fill_color=INK,
        fill_opacity=1,
        stroke_color=COLORS["r"],
        stroke_width=4,
    )
    robot.move_to(beads[0])
    robot.set_z_index(6, family=True)

    halo.add_updater(lambda m, dt: m.rotate(0.12 * dt))
    scene.add(halo)
    scene.play(FadeIn(header, shift=0.1 * UP), run_time=0.55, rate_func=rf.ease_out_cubic)
    scene.play(FadeIn(dial), run_time=0.25)
    scene.play(
        LaggedStart(*[GrowFromCenter(b) for b in beads], lag_ratio=0.1),
        run_time=0.7,
        rate_func=rf.ease_out_back,
    )
    scene.play(GrowFromCenter(robot), FadeIn(counter), FadeIn(caption), run_time=0.35)

    return center, radius, beads, robot


def hop(scene, beads, robot, center, radius, counter, color, dst, dist, total, run, extra=()):
    start = PI / 2 - color * TAU / 6
    path = Arc(radius=radius, start_angle=start, angle=-dist * TAU / 6, arc_center=center)
    path.set_stroke(COLORS[WHEEL[dst]], width=6, opacity=0.9)
    path.set_z_index(1)

    popped = text(f"+{dist}", 26, COLORS[WHEEL[dst]], weight="BOLD")
    popped.move_to(center)
    nxt = counter.copy()
    nxt.become(text(str(total), counter.font_size, weight="MEDIUM").move_to(counter))

    scene.add_sound(tone(dist, 1, 6, 24 + dist * 6))
    scene.play(
        MoveAlongPath(robot, path.copy().set_stroke(opacity=0), rate_func=rf.smooth),
        Create(path, rate_func=rf.smooth),
        beads[dst].animate(rate_func=rf.there_and_back).scale(1.16),
        Transform(counter, nxt),
        FadeIn(popped),
        *extra,
        run_time=run,
    )
    scene.bring_to_front(beads, robot)
    scene.play(FadeOut(path), FadeOut(popped), run_time=max(0.05, run * 0.32))
    robot.move_to(beads[dst])


def follow(scene, beads, robot, center, radius, counter, letters, program):
    color = 0
    total = 0
    steps = len(program)

    for i, ch in enumerate(program):
        dst = WHEEL.index(ch)
        dist = step(color, dst)
        total += dist

        for j, glyph in enumerate(letters):
            glyph.set_color(COLORS[program[j]] if j == i else MUTED)

        hop(
            scene,
            beads,
            robot,
            center,
            radius,
            counter,
            color,
            dst,
            dist,
            total,
            pace(i, steps, 1.05, 0.38),
        )
        color = dst

    scene.play(
        *[glyph.animate.set_color(COLORS[ch]) for glyph, ch in zip(letters, program)],
        run_time=0.25,
    )


def rearrange(scene, beads, robot, center, radius, counter, chips):
    color = 0
    taken = []
    rest = list(range(len(PART2)))
    steps = picks(PART2)

    for i, (dst, dist, total) in enumerate(steps):
        k = next(n for n in rest if PART2[n] == WHEEL[dst])
        rest.remove(k)
        taken.append(k)
        pos = xs(taken + rest)
        run = pace(i, len(steps), 1.05, 0.38)
        hop(
            scene,
            beads,
            robot,
            center,
            radius,
            counter,
            color,
            dst,
            dist,
            total,
            run,
            extra=tuple(chips[n].animate.set_x(pos[n]) for n in pos),
        )
        color = dst


class Day(Scene):
    def construct(self):
        header, counter, caption = frame("Day 2", "Fulminating Farmland")
        center, radius, beads, robot = stage(self, header, counter, caption)
        letters = text(PART1, 30, MUTED, weight="MEDIUM")
        letters.move_to((0.0, ROW_Y, 0.0))
        note = text("in order", 18, MUTED).move_to((0.0, NOTE_Y, 0.0))

        self.play(FadeIn(letters), FadeIn(note), run_time=0.3)
        fan(self, letters)
        follow(self, beads, robot, center, radius, counter, letters, PART1)
        self.wait(1.75)

        chips = text(PART2, 30, weight="MEDIUM")

        for glyph, ch in zip(chips, PART2):
            glyph.set_color(COLORS[ch])

        chips.move_to((0.0, ROW_Y, 0.0))

        zero = text("0", counter.font_size, weight="MEDIUM").move_to(counter)
        nxt = text("part 2", caption.font_size, MUTED).move_to(caption)
        rule = text("longest step", 18, MUTED).move_to(note)
        self.play(
            FadeOut(letters),
            FadeOut(robot),
            Transform(counter, zero),
            Transform(caption, nxt),
            Transform(note, rule),
            *[
                bead.animate.set_opacity(1 if ch in PART2 else 0.22)
                for ch, bead in zip(WHEEL, beads)
            ],
            run_time=0.5,
        )
        robot.move_to(beads[0])
        self.play(FadeIn(robot), *[FadeIn(chip) for chip in chips], run_time=0.35)
        fan(self, chips)
        rearrange(self, beads, robot, center, radius, counter, chips)
        self.wait(1.1)
