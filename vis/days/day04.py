import numpy as np
from manim import (
    UP,
    FadeIn,
    FadeOut,
    GrowFromCenter,
    LaggedStart,
    Line,
    RoundedRectangle,
    Scene,
    Transform,
    VGroup,
    config,
)
from manim import rate_functions as rf

from theme import (
    BAND_BOTTOM,
    BAND_TOP,
    BG,
    COLORS,
    INK,
    MUTED,
    NOTE_Y,
    blip,
    chime,
    fit,
    frame,
    text,
    tone,
)

GAP = 0.05
PART1 = [
    ("rgbrgbrgbr", "rgb"),
    ("??bg?v??", "bvbg"),
]
JOINED = "".join(barcode for barcode, _pattern in PART1)
LOOP = "rgbrgbrgbrrrbgrv"
COUNTER_AT = (0.0, -2.4, 0.0)
CAPTION_AT = (0.0, -3.2, 0.0)
MID = (BAND_TOP + BAND_BOTTOM) / 2


def cell(ch, side):
    known = ch in COLORS
    color = COLORS[ch] if known else MUTED
    box = RoundedRectangle(
        width=side,
        height=side,
        corner_radius=side * 0.26,
        stroke_width=1.4 if known else 2.2,
        stroke_color=color,
        fill_color=color if known else BG,
        fill_opacity=1 if known else 0,
    )
    box.set_z_index(2)

    return box


def centers(count, period, side, group=0.55):
    extra = side * group
    cursor = 0.0
    spots = []

    for i in range(count):
        if i > 0 and i % period == 0:
            cursor += extra

        spots.append(cursor + side / 2)
        cursor += side + GAP

    width = cursor - GAP
    shift = -width / 2

    return [spot + shift for spot in spots]


def side_for(count, period, cap, group=0.55):
    usable = config.frame_width - 0.55
    breaks = (count - 1) // period if count else 0
    room = usable - max(count - 1, 0) * GAP
    denom = count + breaks * group

    return min(cap, room / denom)


def at(x, y):
    return np.array([x, y, 0.0])


def rows_y(side):
    lift = side / 2 + 0.2

    return MID + lift, MID - lift


def place(chars, xs, side, y):
    tiles = VGroup()

    for ch, x in zip(chars, xs):
        tile = cell(ch, side)
        tile.move_to(at(x, y))
        tiles.add(tile)

    return tiles


def phrase(pattern):
    return f"repeat {pattern}"


def show_total(counter, n):
    shown = text(str(n), counter._font_size, weight="MEDIUM")
    shown.move_to(COUNTER_AT)

    return Transform(counter, shown, rate_func=rf.ease_out_cubic)


def retitle(note, body):
    shown = fit(text(body, 18, MUTED), config.frame_width - 0.6)
    shown.move_to((0.0, NOTE_Y, 0.0))

    return Transform(note, shown, rate_func=rf.ease_out_cubic)


def clash_at(barcode, pattern):
    for i, ch in enumerate(barcode):
        if ch != "?" and ch != pattern[i % len(pattern)]:
            return i

    return None


def cross(tile):
    arm = tile.width * 0.28
    center = tile.get_center()
    down = Line(
        center + np.array([-arm, -arm, 0]),
        center + np.array([arm, arm, 0]),
        color=INK,
        stroke_width=3.2,
    )
    up = Line(
        center + np.array([-arm, arm, 0]),
        center + np.array([arm, -arm, 0]),
        color=INK,
        stroke_width=3.2,
    )
    mark = VGroup(down, up)
    mark.set_z_index(8)

    return mark


def printed(barcode, pattern):
    return "".join(pattern[i % len(pattern)] for i in range(len(barcode)))


def fill_blanks(tiles, barcode, pattern, side):
    anims = []

    for i, ch in enumerate(barcode):
        if ch != "?":
            continue

        painted = cell(pattern[i % len(pattern)], side).move_to(tiles[i])
        anims.append(Transform(tiles[i], painted, rate_func=rf.ease_out_cubic))

    return anims


def reject(scene, tiles, barcode, pattern, side, y_bot, note):
    xs = centers(len(barcode), len(barcode), side)
    copies = place(printed(barcode, pattern), xs, side, y_bot)
    scene.play(
        LaggedStart(*[GrowFromCenter(copy) for copy in copies], lag_ratio=0.08),
        retitle(note, phrase(pattern)),
        run_time=0.9,
    )
    scene.wait(0.45)

    bad = clash_at(barcode, pattern)

    if bad is None:
        return

    marks = VGroup(cross(tiles[bad]), cross(copies[bad]))
    scene.play(FadeIn(marks), retitle(note, "doesn't match"), run_time=0.45)
    scene.wait(1.05)
    scene.play(FadeOut(copies), FadeOut(marks), run_time=0.4)


def accept(scene, tiles, barcode, pattern, side, y_top, y_bot, note, slide, label=None):
    title = phrase(pattern) if label is None else label
    xs = centers(len(barcode), len(pattern), side)
    copies = place(printed(barcode, pattern), xs, side, y_bot)

    if slide:
        scene.play(
            *[
                tile.animate(rate_func=rf.ease_out_cubic).move_to(at(x, y_top))
                for tile, x in zip(tiles, xs)
            ],
            retitle(note, title),
            run_time=0.85,
        )
    else:
        scene.play(retitle(note, title), run_time=0.4)

    scene.wait(0.35)
    step = len(pattern)

    for start in range(0, len(copies), step):
        chunk = copies[start : start + step]
        scene.play(
            LaggedStart(*[GrowFromCenter(copy) for copy in chunk], lag_ratio=0.2),
            run_time=0.7,
        )
        scene.wait(0.35)

    blanks = fill_blanks(tiles, barcode, pattern, side)

    if blanks:
        scene.wait(0.3)
        scene.play(*blanks, retitle(note, "a blank can be anything"), run_time=0.7)
        scene.wait(0.85)

    return copies


def lesson(scene, note, counter):
    barcode, pattern = PART1[0]
    side = side_for(len(barcode), len(pattern), 0.42)
    y_top, y_bot = rows_y(side)
    tight = centers(len(barcode), len(barcode), side)
    tiles = place(barcode, tight, side, y_top)
    scene.play(
        LaggedStart(*[GrowFromCenter(tile) for tile in tiles], lag_ratio=0.08),
        FadeIn(note),
        run_time=0.8,
    )
    scene.wait(0.7)
    reject(scene, tiles, barcode, "r", side, y_bot, note)
    copies = accept(scene, tiles, barcode, pattern, side, y_top, y_bot, note, slide=True)
    chime(scene, len(pattern), 1, 5, 140)
    scene.play(show_total(counter, len(pattern)), run_time=0.4)
    scene.wait(1.05)

    return VGroup(tiles, copies)


def wildcard(scene, note, counter, total):
    barcode, pattern = PART1[1]
    side = side_for(len(barcode), len(pattern), 0.55)
    y_top, y_bot = rows_y(side)
    tight = centers(len(barcode), len(barcode), side)
    tiles = place(barcode, tight, side, y_top)
    scene.play(FadeIn(tiles), run_time=0.5)
    scene.wait(0.3)
    reject(scene, tiles, barcode, "rgb", side, y_bot, note)
    copies = accept(scene, tiles, barcode, pattern, side, y_top, y_bot, note, slide=True)
    total += len(pattern)
    chime(scene, total, 1, 16, 110)
    scene.play(show_total(counter, total), run_time=0.4)
    scene.wait(1.0)

    return total, VGroup(tiles, copies)


def same_lines(scene, note, counter):
    gap = 0.9
    rows = VGroup()

    for i, (barcode, _pattern) in enumerate(PART1):
        side = side_for(len(barcode), len(barcode), 0.4)
        xs = centers(len(barcode), len(barcode), side)
        y = MID + gap / 2 - i * gap
        rows.add(place(barcode, xs, side, y))

    scene.play(
        LaggedStart(*[FadeIn(row) for row in rows], lag_ratio=0.25),
        retitle(note, "same lines, one barcode"),
        run_time=0.85,
    )
    scene.wait(1.0)
    scene.play(FadeOut(rows), run_time=0.35)

    side = side_for(len(JOINED), len(LOOP), 0.36)
    y_top, y_bot = rows_y(side)
    xs = centers(len(JOINED), len(LOOP), side)
    tiles = place(JOINED, xs, side, y_top)
    scene.play(FadeIn(tiles), run_time=0.5)
    scene.wait(0.45)
    copies = accept(
        scene,
        tiles,
        JOINED,
        LOOP,
        side,
        y_top,
        y_bot,
        note,
        slide=False,
        label="one loop for both",
    )
    chime(scene, len(LOOP), 1, 16, 150)
    scene.play(show_total(counter, len(LOOP)), run_time=0.45)
    scene.wait(1.15)

    return VGroup(tiles, copies)


SCALE = "roygbv"


def beat(frames):
    return frames / 30


def sound(scene, path):
    scene.renderer.skip_animations = False
    scene.add_sound(path)


def hear(scene, ch):
    sound(scene, tone(SCALE.index(ch), 0, len(SCALE) - 1, 90))


def click(scene):
    sound(scene, blip(988, 24))


def knock(scene):
    sound(scene, blip(120, 110))


def marker(side):
    ring = RoundedRectangle(
        width=side + 0.1,
        height=side + 0.1,
        corner_radius=side * 0.28,
        stroke_color=INK,
        stroke_width=2.6,
        fill_opacity=0,
    )
    ring.set_z_index(6)

    return ring


def spread(tiles, period, side, y):
    xs = centers(len(tiles), period, side, 1.0)

    return [
        tile.animate(rate_func=rf.ease_out_cubic).set_opacity(1).move_to(at(x, y))
        for tile, x in zip(tiles, xs)
    ]


def stride(scene, tiles, barcode, start, period, ring, hold, reveal):
    slots = list(range(start, len(barcode), period))
    scene.play(
        *[tile.animate.set_opacity(1 if i in slots else 0.18) for i, tile in enumerate(tiles)],
        run_time=beat(5),
    )
    seen = None
    anchor = None

    for i in slots:
        ch = barcode[i]

        if ch == "?":
            click(scene)
        else:
            hear(scene, ch)

        if reveal:
            ring.move_to(tiles[i])
            scene.play(FadeIn(ring), run_time=beat(4))
            reveal = False
        else:
            scene.play(
                ring.animate(rate_func=rf.linear).move_to(tiles[i]),
                run_time=beat(6),
            )

        if ch == "?":
            scene.wait(beat(hold))

            continue

        if seen is None or anchor is None or ch == seen:
            scene.wait(beat(hold))
            seen = ch

            if anchor is None:
                anchor = i

            continue

        knock(scene)
        marks = VGroup(cross(tiles[anchor]), cross(tiles[i]))
        scene.play(FadeIn(marks), run_time=beat(6))
        scene.wait(beat(12))
        scene.play(
            FadeOut(marks),
            *[tile.animate.set_opacity(1) for tile in tiles],
            run_time=beat(4),
        )

        return False

    return True


def walk(scene, barcode, tiles, side, y, note, counter, hold):
    ring = marker(side)
    visible = False

    for period in range(1, len(barcode) + 1):
        if visible:
            scene.play(FadeOut(ring), run_time=beat(3))

        scene.play(
            retitle(note, f"try {period}"),
            *spread(tiles, period, side, y),
            run_time=beat(18),
        )
        failed = False
        reveal = True

        for start in range(period):
            ok = stride(scene, tiles, barcode, start, period, ring, hold, reveal)
            reveal = False
            visible = True

            if ok:
                continue

            failed = True
            break

        if failed:
            continue

        sound(scene, tone(period, 1, 16, 140))
        scene.play(
            *[tile.animate.set_opacity(1) for tile in tiles],
            FadeOut(ring),
            retitle(note, f"length {period}"),
            show_total(counter, period),
            run_time=beat(8),
        )
        scene.wait(beat(20))

        return tiles

    return tiles


def search(scene, barcode, note, counter, hold):
    side = side_for(len(barcode), 1, 0.52, 1.0)
    xs = centers(len(barcode), len(barcode), side, 1.0)
    tiles = place(barcode, xs, side, MID)
    scene.play(
        LaggedStart(*[GrowFromCenter(tile) for tile in tiles], lag_ratio=0.08),
        run_time=beat(12),
    )
    scene.wait(beat(8))

    return walk(scene, barcode, tiles, side, MID, note, counter, hold)


def pair_tiles(rows, side):
    gap = side + 0.55
    tiles = VGroup()

    for i, row in enumerate(rows):
        xs = centers(len(row), len(row), side, 1.0)
        y = MID + gap / 2 - i * gap
        tiles.add(*place(row, xs, side, y))

    return tiles


class Day(Scene):
    def construct(self):
        header, counter, caption = frame("Day 4", "Perilous Pier")
        note = text("try 1", 18, MUTED).move_to((0.0, NOTE_Y, 0.0))
        self.play(
            FadeIn(header, shift=0.1 * UP),
            FadeIn(caption),
            FadeIn(counter),
            FadeIn(note),
            run_time=beat(12),
            rate_func=rf.ease_out_cubic,
        )

        shown = search(self, "rg?rg?", note, counter, 18)

        side = side_for(4, 1, 0.55, 1.0)
        tiles = pair_tiles(("rr", "gg"), side)
        nxt = text("part 2", caption._font_size, MUTED).move_to(CAPTION_AT)
        self.play(
            FadeOut(shown),
            Transform(caption, nxt, rate_func=rf.ease_out_cubic),
            show_total(counter, 0),
            retitle(note, "two barcodes"),
            run_time=beat(8),
        )
        self.play(
            LaggedStart(*[GrowFromCenter(tile) for tile in tiles], lag_ratio=0.12),
            run_time=beat(12),
        )
        self.wait(beat(46))
        walk(self, "rr" + "gg", tiles, side, MID, note, counter, 14)
