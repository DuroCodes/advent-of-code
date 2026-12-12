from pathlib import Path

import numpy as np
from manim import (
    UP,
    FadeIn,
    LaggedStart,
    RoundedRectangle,
    Scene,
    Transform,
    VGroup,
    config,
)
from manim import rate_functions as rf

from theme import GREEN, INK, MUTED, NOTE_Y, blip, fit, frame, text, tone

INPUT = Path(__file__).resolve().parents[2] / "2026" / "input" / "day5.txt"
SCREEN = 52


def at(x, y):
    return np.array([x, y, 0.0])


def buttons():
    return [token.strip("[]") for token in INPUT.read_text().split()]


def apply(value, key):
    if key == "oct":
        return int(format(value, "o"))

    if key == "bksp":
        return value // 10

    if key.startswith("*"):
        return value * int(key[1:])

    if key.startswith("/"):
        return value // int(key[1:])

    if "->" in key:
        src, dst = key.split("->")

        return int(str(value).replace(src, dst))

    return value * 10 + int(key)


def search(keys):
    seen = {0}
    edge = {0}
    came: dict[int, tuple[str, ...]] = {0: ()}
    waves = []

    while edge:
        found = []
        blocked = None

        for value in sorted(edge):
            for key in keys:
                nxt = apply(value, key)
                path = came[value] + (key,)

                if nxt > 9999:
                    blocked = blocked or (value, key, path)
                    continue

                if nxt in seen:
                    continue

                seen.add(nxt)
                came[nxt] = path
                found.append((nxt, key, path))

        if not found:
            break

        edge = {value for value, _key, _path in found}
        waves.append((found, blocked))

    return waves


def chunk(items, n):
    if len(items) <= n:
        return [[item] for item in items]

    size = (len(items) + n - 1) // n

    return [items[i : i + size] for i in range(0, len(items), size)]


def steps_for(n):
    if n <= 16:
        return n

    if n <= 80:
        return 10

    return 4


def frames(n):
    return n / config.frame_rate


def step_time(n, i, steps):
    if n <= 4:
        return frames(12)

    if steps == n:
        span = 0 if steps <= 1 else i / (steps - 1)
        count = round(5 + (3 - 5) * span)

        return frames(count)

    return frames(6)


def ping(scene, value, ms=28):
    scene.renderer.skip_animations = False
    scene.add_sound(tone(value, 0, 9999, ms))


def chip(label):
    box = RoundedRectangle(
        width=1.28,
        height=0.42,
        corner_radius=0.08,
        stroke_color=MUTED,
        stroke_width=1.4,
        fill_opacity=0,
    )
    name = fit(text(label, 20), 1.12)
    name.move_to(box)

    return box, name


def keypad(keys):
    pad = VGroup()
    chips = {}

    for key in keys:
        box, name = chip(f"[{key}]")
        pad.add(VGroup(box, name))
        chips[key] = (box, name)

    pad.arrange_in_grid(rows=3, cols=3, buff=(0.1, 0.1))
    pad.move_to(at(0, -0.15))

    return chips, pad


def light(box, name):
    return [
        box.animate.set_stroke(GREEN, width=2.2),
        name.animate.set_color(GREEN),
    ]


def unlight(held):
    box, name = held

    return [
        box.animate.set_stroke(MUTED, width=1.4),
        name.animate.set_color(INK),
    ]


def reading(value, spot):
    shown = text(str(value), SCREEN, weight="MEDIUM")
    shown.move_to(spot)

    return shown


def program(path, y):
    limit = config.frame_width - 0.5
    shown = text("".join(f"[{key}]" for key in path), 18, MUTED)

    while shown.width > limit and len(path) > 1:
        path = path[1:]
        shown = text("".join(f"[{key}]" for key in path), 18, MUTED)

    shown.move_to(at(0, y))

    return shown


def sum_text(total, size, where):
    shown = text(str(total), size, weight="MEDIUM")
    fit(shown, config.frame_width - 0.4)
    shown.move_to(where)

    return shown


def show(
    scene,
    chips,
    held,
    screen,
    note,
    counter,
    value,
    key,
    path,
    total,
    spot,
    line_y,
    where,
    size,
    run,
):
    anims = [
        Transform(screen, reading(value, spot)),
        Transform(note, program(path, line_y)),
        Transform(counter, sum_text(total, size, where)),
    ]

    if key is not None:
        box, name = chips[key]

        if held and held[0] is not box:
            anims += unlight(held)

        if not held or held[0] is not box:
            anims += light(box, name)

        held = (box, name)

    ping(scene, value)
    scene.play(*anims, run_time=run, rate_func=rf.ease_out_cubic)

    return held


def pour(scene, chips, held, screen, note, counter, found, total, spot, line_y, where, size):
    groups = chunk(found, steps_for(len(found)))

    for i, group in enumerate(groups):
        total += sum(value for value, _key, _path in group)
        value, key, path = group[-1]
        held = show(
            scene,
            chips,
            held,
            screen,
            note,
            counter,
            value,
            key,
            path,
            total,
            spot,
            line_y,
            where,
            size,
            step_time(len(found), i, len(groups)),
        )

    return held, total


def refuse(scene, chips, held, screen, note, value, key, path, spot, line_y):
    scene.play(Transform(screen, reading(value, spot)), run_time=0.3, rate_func=rf.ease_out_cubic)
    box, name = chips[key]
    anims = []

    if held and held[0] is not box:
        anims += unlight(held)

    anims += light(box, name)
    anims.append(Transform(note, program(path, line_y)))
    scene.renderer.skip_animations = False
    scene.add_sound(blip(180, 60))
    scene.play(*anims, run_time=frames(14), rate_func=rf.ease_out_cubic)
    scene.wait(0.4)

    return (box, name)


class Day(Scene):
    def construct(self):
        keys = buttons()
        waves = search(keys)
        header, counter, caption = frame("Day 5", "Rhythmic Factory")
        chips, pad = keypad(keys)
        screen = text("0", SCREEN, weight="MEDIUM")
        screen.next_to(pad, UP, buff=0.38)
        spot = screen.get_center()
        line_y = pad.get_bottom()[1] - 0.32
        note = text(" ", 18, MUTED).move_to(at(0, line_y))
        rule = text("three presses", 18, MUTED).move_to(at(0, NOTE_Y))
        size = counter.font_size
        where = counter.get_center()
        held = None
        total = 0
        blocked = False

        self.play(
            FadeIn(header, shift=0.1 * UP),
            FadeIn(caption),
            FadeIn(counter),
            FadeIn(rule),
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )
        self.play(
            LaggedStart(*[FadeIn(key) for key in pad], lag_ratio=0.05),
            FadeIn(screen),
            FadeIn(note),
            run_time=frames(21),
        )
        self.wait(0.3)

        for i, (found, block) in enumerate(waves):
            if i == 3:
                self.wait(1.0)
                label = text("part 2", caption.font_size, MUTED).move_to(caption)
                nxt = fit(text("nothing past four digits", 18, MUTED), config.frame_width - 0.6)
                nxt.move_to(rule)
                anims = [Transform(caption, label), Transform(rule, nxt)]

                if held:
                    anims += unlight(held)
                    held = None

                self.play(*anims, run_time=frames(14), rate_func=rf.ease_out_cubic)
                self.wait(1.0)

            if block and not blocked:
                value, key, path = block
                held = refuse(self, chips, held, screen, note, value, key, path, spot, line_y)
                blocked = True

            held, total = pour(
                self,
                chips,
                held,
                screen,
                note,
                counter,
                found,
                total,
                spot,
                line_y,
                where,
                size,
            )

        self.wait(1.5)
