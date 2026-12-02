from collections import Counter

import numpy as np
from manim import (
    UP,
    FadeIn,
    FadeOut,
    GrowFromCenter,
    LaggedStart,
    Rectangle,
    Scene,
    Transform,
    VGroup,
    config,
)
from manim import rate_functions as rf

from theme import BAND_TOP, CLAY, COLORS, INK, MUTED, NOTE_Y, fit, frame, pace, text, tone

SAMPLE = [
    57,
    57,
    55,
    57,
    76,
    78,
    57,
    45,
    43,
    78,
    43,
    76,
    43,
    78,
    57,
    45,
    57,
    76,
    43,
    43,
    76,
]
PAINTS = (COLORS["y"], COLORS["b"], COLORS["r"])


def ranked(most):
    counts = Counter(SAMPLE)
    ids = sorted(counts, key=lambda n: counts[n], reverse=most)[:3]
    product = ids[0] * ids[1] * ids[2]
    shown = "  ×  ".join(str(n) for n in ids)

    return ids, f"{shown}   =   {product:,}"


def bar(height, x, color, base):
    rect = Rectangle(
        width=0.34,
        height=max(height, 0.04),
        fill_color=color,
        fill_opacity=1,
        stroke_width=0,
    )
    rect.move_to(np.array([x, base + height / 2, 0]))

    return rect


def show(scene, bars, names, order, winners, label, formula, counter):
    note = text(label, 18, MUTED).move_to((0.0, NOTE_Y, 0.0))
    product = text(formula, 24)
    fit(product, config.frame_width - 0.8)
    product.move_to(counter)

    scene.add_sound(tone(max(winners), min(SAMPLE), max(SAMPLE), 140))
    scene.play(
        *[bars[n].animate.set_fill(paint).set_opacity(1) for n, paint in zip(winners, PAINTS)],
        *[bars[n].animate.set_fill(CLAY).set_opacity(0.2) for n in order if n not in winners],
        *[
            names[i].animate.set_color(INK).set_opacity(1)
            for i, n in enumerate(order)
            if n in winners
        ],
        *[names[i].animate.set_opacity(0.35) for i, n in enumerate(order) if n not in winners],
        FadeIn(note, shift=0.06 * UP),
        Transform(counter, product),
        run_time=0.55,
    )

    return note


class Day(Scene):
    def construct(self):
        order = list(dict.fromkeys(SAMPLE))
        counts = {n: 0 for n in order}
        header, counter, caption = frame("Day 1", "Dusty Shed")
        counter.set_opacity(0)
        reading = text(str(SAMPLE[0]), 34, weight="MEDIUM")
        reading.move_to(UP * (BAND_TOP - 0.28))

        span = min(config.frame_width - 1.1, 8.5)
        xs = np.linspace(-span / 2, span / 2, len(order))
        name_y = -1.2
        names = VGroup()
        bars = {}

        for n, x in zip(order, xs):
            name = text(str(n), 18, MUTED)
            name.move_to(np.array([x, name_y, 0]))
            names.add(name)

        base = names.get_top()[1] + 0.16
        ceiling = reading.get_bottom()[1] - 0.28
        unit = (ceiling - base) / max(Counter(SAMPLE).values())

        for n, x in zip(order, xs):
            bars[n] = bar(0.04, x, CLAY, base)

        self.add(counter)
        self.play(
            FadeIn(header, shift=0.1 * UP),
            FadeIn(caption),
            run_time=0.55,
            rate_func=rf.ease_out_cubic,
        )
        self.play(
            LaggedStart(*[GrowFromCenter(bars[n]) for n in order], lag_ratio=0.08),
            FadeIn(names),
            FadeIn(reading),
            run_time=0.7,
        )

        steps = len(SAMPLE)

        for i, n in enumerate(SAMPLE):
            counts[n] += 1
            grown = bar(unit * counts[n], bars[n].get_x(), CLAY, base)
            shown = text(str(n), 34, COLORS["y"], weight="MEDIUM")
            shown.move_to(reading)
            run = pace(i, steps, 0.36, 0.05)
            self.add_sound(tone(n, min(SAMPLE), max(SAMPLE), 30))
            self.play(
                Transform(bars[n], grown),
                Transform(reading, shown),
                run_time=run,
                rate_func=rf.ease_out_cubic,
            )

        self.play(FadeOut(reading), run_time=0.25)
        winners, formula = ranked(True)
        note = show(self, bars, names, order, winners, "most common", formula, counter)
        self.wait(1.9)

        nxt = text("part 2", caption.font_size, MUTED).move_to(caption)
        blank = text("0", counter.font_size).move_to(counter)
        blank.set_opacity(0)
        self.play(
            FadeOut(note),
            Transform(caption, nxt),
            Transform(counter, blank),
            *[bars[n].animate.set_fill(CLAY).set_opacity(1) for n in order],
            *[name.animate.set_color(MUTED).set_opacity(1) for name in names],
            run_time=0.5,
        )
        winners, formula = ranked(False)
        show(self, bars, names, order, winners, "least common", formula, counter)
        self.wait(1.2)
