from pathlib import Path

import numpy as np
from manim import (
    DOWN,
    UP,
    ArcBetweenPoints,
    Create,
    FadeIn,
    FadeOut,
    LaggedStart,
    Line,
    Mobject,
    MoveAlongPath,
    Scene,
    Text,
    Transform,
    VGroup,
    config,
)
from manim import rate_functions as rf

from theme import (
    COLORS,
    GREEN,
    INK,
    MUTED,
    NOTE_Y,
    chime,
    fit,
    frame,
    pace,
    text,
)

INPUT = Path(__file__).resolve().parents[2] / "2026" / "input" / "day8.txt"
SHIFT = 100_000_000_000_000
SHOW = 5
MARK = COLORS["y"]
MID = np.array([0.0, -0.04, 0.0])


def frames(n):
    return n / config.frame_rate


def isqrt(n):
    if n == 0:
        return 0

    guess = isqrt(n >> 2) << 1
    nxt = guess + 1

    return nxt if nxt * nxt <= n else guess


def triangular(need):
    n = (isqrt(need * 8 + 1) - 1) // 2

    return n if n * (n + 1) // 2 >= need else n + 1


def source(seed_len, pos):
    n = triangular(pos - seed_len + 1)
    off = pos - seed_len - n * (n - 1) // 2

    return n * 2 - 2 - off


def trace(seed, pos):
    found = []

    while pos >= len(seed):
        found.append(pos)
        pos = source(len(seed), pos)

    found.append(pos)

    return found


def letter_at(seed, pos):
    while pos >= len(seed):
        pos = source(len(seed), pos)

    return seed[pos]


def password(seed, start, length, shift=0):
    at = start + shift - 1

    return "".join(letter_at(seed, at + i) for i in range(length))


def build(seed, need):
    word = list(seed)
    step = 1

    while len(word) < need:
        word.extend(word[step - 1 : step * 2 - 1][::-1])
        step += 1

    return "".join(word)


def line_of(chars, size, color=INK):
    block = Text(
        chars,
        font="Menlo",
        font_size=size,
        weight="MEDIUM",
        disable_ligatures=True,
        color=color,
    )
    fit(block, config.frame_width - 0.55)
    block.move_to(MID)

    return block


def centered(origin, n):
    mid_x = (origin[0][0] + origin[n - 1][0]) / 2

    return [p + np.array([-mid_x, 0.0, 0.0]) for p in origin]


def say(body):
    shown = text(body, 18, MUTED)
    fit(shown, config.frame_width - 0.6)
    shown.move_to((0.0, NOTE_Y, 0.0))

    return shown


def reading(counter, body, size, where):
    shown = text(body, size, weight="MEDIUM")
    fit(shown, config.frame_width - 0.55)
    shown.move_to(where)

    return Transform(counter, shown)


def hop(pos):
    label = text(f"{pos + 1:,}", 24, weight="MEDIUM")
    fit(label, config.frame_width - 0.6)

    return label


def stem(src, dst, color=MUTED):
    start = src.get_bottom() + DOWN * 0.03
    end = dst.get_top() + UP * 0.05

    return Line(start, end, stroke_width=2.2, color=color)


def rule(left, right, left_w, right_w, y):
    return Line(
        np.array([left[0] - left_w / 2, y, 0.0]),
        np.array([right[0] + right_w / 2, y, 0.0]),
        stroke_width=3.5,
        color=MARK,
    )


def arc_to(mob, end):
    start = mob.get_center()
    angle = 0.55 if end[0] >= start[0] else -0.55

    return MoveAlongPath(mob, ArcBetweenPoints(start, end, angle=angle))


def foot(mob):
    y = mob.get_bottom()[1] - 0.07

    return Line(
        np.array([mob.get_left()[0], y, 0.0]),
        np.array([mob.get_right()[0], y, 0.0]),
        stroke_width=2.2,
        color=MARK,
    )


def park(group):
    group.shift(0.1 * DOWN)

    for glyph in group:
        glyph.set_opacity(0)

    return group


def rise(group, lag):
    return LaggedStart(
        *[glyph.animate.shift(0.1 * UP).set_opacity(1) for glyph in group],
        lag_ratio=lag,
    )


class Day(Scene):
    def construct(self):
        raw = dict(line.split(": ", 1) for line in INPUT.read_text().splitlines())
        seed = raw["Seed"]
        start = int(raw["Password start"])
        length = int(raw["Password length"])
        word = build(seed, start + length - 1)
        answer = word[start - 1 : start - 1 + length]
        later = password(seed, start, length, SHIFT)
        chain = trace(seed, start + SHIFT - 1)
        header, counter, caption = frame("Day 8", "Word Pass")
        size = counter.font_size
        where = counter.get_center()
        demo = word[: len(seed) + SHOW * (SHOW + 1) // 2]
        block = line_of(demo, 48)
        letters = list(block)
        origin = [mob.get_center().copy() for mob in letters]

        for mob, pos in zip(letters, centered(origin, len(seed))):
            mob.move_to(pos)

        for mob in letters[len(seed) :]:
            mob.set_opacity(0)

        note = say("reversing slices")
        chime(self, 0, 0, 1, 28)
        self.play(
            FadeIn(header, shift=0.1 * UP),
            FadeIn(caption),
            FadeIn(counter),
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )
        self.add(block)
        chime(self, 1, 0, 1, 36)
        self.play(
            *[mob.animate.set_opacity(1) for mob in letters[: len(seed)]],
            FadeIn(note),
            run_time=frames(18),
            rate_func=rf.ease_out_cubic,
        )
        self.wait(0.4)

        shown = len(seed)
        previous: list[Mobject] = []
        mark = None
        bar_y = min(mob.get_bottom()[1] for mob in letters) - 0.07

        for i, step in enumerate(range(1, SHOW + 1)):
            src = letters[step - 1 : step * 2 - 1]
            copies = letters[shown : shown + step]
            placed = centered(origin, shown + step)
            src_ids = {id(mob) for mob in src}
            restore_ids = {id(mob) for mob in previous if id(mob) not in src_ids}
            flights = []

            for k, mob in enumerate(copies):
                mob.move_to(src[-(k + 1)])
                mob.set_color(GREEN)
                mob.set_opacity(1)
                flights.append(arc_to(mob, placed[shown + k]))

            moving = []

            for j, mob in enumerate(letters[:shown]):
                anim = mob.animate.move_to(placed[j])

                if id(mob) in src_ids:
                    anim = anim.set_color(MARK)
                elif id(mob) in restore_ids:
                    anim = anim.set_color(INK)

                moving.append(anim)

            there = rule(
                placed[step - 1],
                placed[step * 2 - 2],
                src[0].width,
                src[-1].width,
                bar_y,
            )
            bar = FadeIn(there) if mark is None else Transform(mark, there)
            mark = there if mark is None else mark
            chime(self, step, 1, SHOW, 24)
            self.play(
                *moving,
                *flights,
                bar,
                run_time=pace(i, SHOW, frames(28), frames(18)),
                rate_func=rf.ease_in_out_cubic,
            )
            previous = [*src, *copies]
            shown += step

        found = line_of(answer, 64, MARK)
        found_rule = foot(found)
        park(found)
        self.add(found)
        assert mark is not None

        chime(self, 0, 0, 1, 18)
        self.play(
            FadeOut(block),
            FadeOut(mark),
            run_time=frames(10),
            rate_func=rf.ease_in_cubic,
        )
        chime(self, 1, 0, 1, 70)
        self.play(
            rise(found, 0.045),
            Create(found_rule),
            Transform(note, say(f"at letter {start}")),
            reading(counter, answer, size, where),
            run_time=frames(20),
            rate_func=rf.ease_out_cubic,
        )
        self.wait(1.1)

        nxt = text("part 2", caption.font_size, MUTED).move_to(caption)
        labels = [hop(pos) for pos in chain[:-1]]
        col = VGroup(*labels)
        col.arrange(DOWN, buff=0.2)

        if col.height > 1.7:
            col.scale_to_fit_height(1.7)

        col.move_to(np.array([0.0, 0.38, 0.0]))
        links = [stem(a, b) for a, b in zip(labels, labels[1:])]
        strip = line_of(seed, 40, MUTED)
        strip[chain[-1]].set_color(MARK)
        strip.next_to(labels[-1], DOWN, buff=0.42)
        leaf = stem(labels[-1], strip[chain[-1]], MARK)
        park(strip)
        self.add(strip)
        final = line_of(later, 64, MARK)
        final_rule = foot(final)
        park(final)
        self.add(final)
        answer_line = text(later, size, weight="MEDIUM")
        fit(answer_line, config.frame_width - 0.55)
        answer_line.move_to(where)
        chime(self, 0, 0, 1, 24)
        self.play(
            FadeOut(found),
            FadeOut(found_rule),
            FadeOut(counter),
            Transform(caption, nxt),
            Transform(note, say("following the letter back")),
            run_time=frames(16),
            rate_func=rf.ease_in_cubic,
        )
        chime(self, 0, 0, 1, 40)
        self.play(
            FadeIn(labels[0], shift=0.08 * UP),
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )

        for i, (link, label) in enumerate(zip(links, labels[1:])):
            chime(self, len(labels) - i, 0, len(labels), 16)
            self.play(
                Create(link),
                FadeIn(label, shift=0.06 * DOWN),
                run_time=frames(10),
                rate_func=rf.ease_out_cubic,
            )

        chime(self, 1, 0, 1, 48)
        self.play(
            Create(leaf),
            rise(strip, 0.06),
            Transform(note, say("back in the seed")),
            run_time=frames(16),
            rate_func=rf.ease_out_cubic,
        )
        self.wait(1.05)
        self.play(
            *[FadeOut(mob) for mob in (*labels, *links, leaf, strip)],
            run_time=frames(12),
            rate_func=rf.ease_in_cubic,
        )
        chime(self, 1, 0, 1, 70)
        self.play(
            rise(final, 0.045),
            Create(final_rule),
            FadeIn(answer_line, shift=0.08 * UP),
            Transform(note, say("password found")),
            run_time=frames(18),
            rate_func=rf.ease_out_cubic,
        )
        self.wait(1.3)
