from collections import defaultdict
from pathlib import Path

import numpy as np
from manim import (
    UP,
    Circle,
    FadeIn,
    FadeOut,
    GrowFromCenter,
    Scene,
    Transform,
    VGroup,
    config,
)
from manim import rate_functions as rf

from theme import (
    BAND_BOTTOM,
    BAND_TOP,
    CLAY,
    COLORS,
    GREEN,
    INK,
    MUTED,
    NOTE_Y,
    TRACK,
    chime,
    frame,
    text,
)

INPUT = Path(__file__).resolve().parents[2] / "2026" / "input" / "day6.txt"
ANCHORS = ((1, (47, 30)), (2, (29, 59)), (3, (56, 35)))
TARGET = 2026
MARKS = (COLORS["r"], COLORS["y"], COLORS["b"])
MID = (BAND_TOP + BAND_BOTTOM) / 2


def frames(n):
    return n / config.frame_rate


def parse(raw):
    lights = defaultdict(set)

    for line in raw.splitlines():
        head, rest = line.split("-")
        id = int(head)

        for other in rest.split(","):
            other = int(other)
            lights[id].add(other)
            lights[other].add(id)

    return lights


def distances(lights, starts):
    dist = {start: 0 for start in starts}
    edge = list(starts)
    depth = 1

    while edge:
        nxt = []

        for id in edge:
            for other in lights[id]:
                if other in dist:
                    continue

                dist[other] = depth
                nxt.append(other)

        edge = nxt
        depth += 1

    return dist


def corners_of(lights):
    return [id for id, nxt in lights.items() if len(nxt) == 2]


def middle(lights, corners):
    reach = [distances(lights, [corner]) for corner in corners]

    return next(
        id
        for id in lights
        if all(reach[0][id] == reach[k][id] for k in range(1, len(reach)))
    )


def shared(lights, left, down, skip):
    for nxt in lights[left]:
        if nxt != skip and nxt in lights[down]:
            return nxt

    return None


def free(lights, pos, id):
    placed = set(pos.values())

    for nxt in lights[id]:
        if nxt not in placed:
            return nxt

    return None


def assemble(lights):
    corner = corners_of(lights)[0]
    right, down = list(lights[corner])[:2]
    pos = {(0, 0): corner, (1, 0): right, (0, 1): down}
    layers = [[(corner, (0, 0)), (right, (1, 0)), (down, (0, 1))]]
    s = 2

    while len(pos) < len(lights):
        count = len(pos)
        born = []
        interior = {}

        for x in range(1, s):
            y = s - x
            left = pos.get((x - 1, y))
            below = pos.get((x, y - 1))
            back = pos.get((x - 1, y - 1))

            if left is None or below is None or back is None:
                continue

            found = shared(lights, left, below, back)

            if found is not None:
                interior[(x, y)] = found
                born.append((found, (x, y)))

        pos = {**pos, **interior}

        for dx, dy in ((1, 0), (0, 1)):
            at = pos.get(((s - 1) * dx, (s - 1) * dy))

            if at is None:
                continue

            found = free(lights, pos, at)

            if found is None:
                continue

            coord = (s * dx, s * dy)
            pos[coord] = found
            born.append((found, coord))

        if len(pos) == count:
            break

        layers.append(born)
        s += 1

    return layers, {id: coord for coord, id in pos.items()}


def turn(x, y, kind):
    match kind:
        case 0:
            return (x, y)
        case 1:
            return (-y, x)
        case 2:
            return (-x, -y)
        case 3:
            return (y, -x)
        case 4:
            return (x, -y)
        case 5:
            return (-x, y)
        case 6:
            return (y, x)
        case _:
            return (-y, -x)


def world_of(local):
    ax, ay = local[ANCHORS[0][0]]

    for kind in range(8):
        x, y = turn(ax, ay, kind)
        slide = (ANCHORS[0][1][0] - x, ANCHORS[0][1][1] - y)
        fits = True

        for id, goal in ANCHORS:
            lx, ly = local[id]
            x, y = turn(lx, ly, kind)

            if (x + slide[0], y + slide[1]) != goal:
                fits = False

        if fits:
            return {
                id: (turn(px, py, kind)[0] + slide[0], turn(px, py, kind)[1] + slide[1])
                for id, (px, py) in local.items()
            }

    raise RuntimeError("anchors do not match the grid")


def rings_of(lights, corners):
    dist = distances(lights, corners)
    rings = defaultdict(list)

    for id, depth in dist.items():
        rings[depth].append(id)

    return rings


def fit_cell(span):
    avail_w = config.frame_width - 0.55
    avail_h = BAND_TOP - BAND_BOTTOM - 0.28

    return min(avail_w / span, avail_h / span)


def origin_for(spots):
    xs = [x for x, _y in spots.values()]
    ys = [y for _x, y in spots.values()]
    minx, maxx = min(xs), max(xs)
    miny, maxy = min(ys), max(ys)
    cell = fit_cell(maxx - minx)
    width = (maxx - minx) * cell
    height = (maxy - miny) * cell

    return cell, -width / 2, MID - height / 2, minx, miny


def pt(origin, coord):
    cell, ox, oy, minx, miny = origin
    x, y = coord

    return np.array([ox + (x - minx) * cell, oy + (y - miny) * cell, 0.0])


def lamp(cell):
    dot = Circle(radius=cell * 0.42, stroke_width=0, fill_color=TRACK, fill_opacity=1)
    dot.set_z_index(2)

    return dot


def grow_time(i, _n):
    if i == 0:
        return frames(8)

    if i < 4:
        return frames(4)

    return frames(1)


def grow(scene, layers, origin):
    cell = origin[0]
    field = VGroup()
    dots = {}
    previous = []
    scene.add(field)

    for i, layer in enumerate(layers):
        born = []

        for id, coord in layer:
            dot = lamp(cell)
            dot.move_to(pt(origin, coord))
            dot.set_opacity(0)
            dots[id] = dot
            field.add(dot)
            born.append(dot)

        anims = [dot.animate.set_opacity(1).set_fill(INK) for dot in born]

        if previous:
            anims += [dot.animate.set_fill(TRACK) for dot in previous]

        chime(scene, i, 0, len(layers) - 1, 34 if i == 0 else 18)
        scene.play(*anims, run_time=grow_time(i, len(layers)), rate_func=rf.linear)
        previous = born

    return field, dots, previous


def retitle(note, body):
    shown = text(body, 18, MUTED).move_to((0.0, NOTE_Y, 0.0))

    return Transform(note, shown)


def reading(counter, body, size, where):
    shown = text(body, size, weight="MEDIUM").move_to(where)

    return Transform(counter, shown)


def step_time(depth, last):
    if depth == 0:
        return frames(14)

    span = (depth - 1) / (last - 2)

    return frames(round(6 + (3 - 6) * span))


def paint(dots, ids, color):
    return [dots[id].animate.set_fill(color) for id in ids]


def sweep(scene, dots, rings, center, counter, note, size, where):
    last = max(rings)
    previous = None

    for depth in range(last):
        ring = rings[depth]
        scene.bring_to_front(*[dots[id] for id in ring])
        anims = paint(dots, ring, INK)

        if previous is not None:
            anims += paint(dots, previous, CLAY)

        chime(scene, depth, 0, last, 36 if depth == 0 else 22)
        scene.play(*anims, run_time=step_time(depth, last), rate_func=rf.linear)
        previous = ring

    dot = dots[center]
    scene.bring_to_front(dot)
    marker = Circle(
        radius=dot.radius * 3.2,
        stroke_color=GREEN,
        stroke_width=2.4,
        fill_opacity=0,
    )
    marker.move_to(dot)
    marker.set_z_index(3)
    chime(scene, last, 0, last, 70)
    scene.play(
        *paint(dots, previous, CLAY),
        dot.animate.set_fill(GREEN).scale(2.1),
        GrowFromCenter(marker),
        reading(counter, str(center), size, where),
        retitle(note, "the middle"),
        run_time=frames(14),
        rate_func=rf.ease_out_cubic,
    )

    return marker


def margin_label(body, point, color, half, size=18, side=None):
    label = text(str(body), size, color, weight="MEDIUM")
    label.set_z_index(7)
    rel = np.array(point) - np.array([0.0, MID, 0.0])

    if side == "left":
        use_x, sign = True, -1
    elif side == "right":
        use_x, sign = True, 1
    else:
        use_x = abs(rel[0]) >= abs(rel[1]) or rel[1] < 0
        sign = (1 if rel[0] >= 0 else -1) if use_x else (1 if rel[1] >= 0 else -1)

    if use_x:
        edge = sign * half
        shift = sign * (label.width / 2 + 0.1)
        label.move_to(np.array([edge + shift, point[1], 0.0]))
    else:
        edge = MID + sign * half
        shift = sign * (label.height / 2 + 0.08)
        label.move_to(np.array([point[0], edge + shift, 0.0]))

    return label


class Day(Scene):
    def construct(self):
        lights = parse(INPUT.read_text())
        corners = corners_of(lights)
        layers, local = assemble(lights)
        world = world_of(local)
        center = middle(lights, corners)
        rings = rings_of(lights, corners)
        origin = origin_for(local)
        landed = origin_for(world)
        half = origin[0] * 40 / 2
        x, y = world[TARGET]
        header, counter, caption = frame("Day 6", "Obscured Airfield")
        note = text("from a corner", 18, MUTED).move_to((0.0, NOTE_Y, 0.0))
        size = counter.font_size
        where = counter.get_center()

        self.play(
            FadeIn(header, shift=0.1 * UP),
            FadeIn(caption),
            FadeIn(counter),
            FadeIn(note),
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )
        _field, dots, fringe = grow(self, layers, origin)
        self.play(
            *[dot.animate.set_fill(TRACK) for dot in fringe],
            retitle(note, "four corners"),
            run_time=frames(10),
            rate_func=rf.ease_out_cubic,
        )
        marker = sweep(self, dots, rings, center, counter, note, size, where)
        self.wait(1.0)

        nxt = text("part 2", caption.font_size, MUTED).move_to(caption)
        names = [
            (id, color, margin_label(id, dots[id].get_center(), color, half))
            for (id, _goal), color in zip(ANCHORS, MARKS)
        ]
        self.bring_to_front(*[dots[id] for id, _goal in ANCHORS])
        self.play(
            FadeOut(marker),
            dots[center].animate.scale(1 / 2.1).set_fill(CLAY),
            Transform(caption, nxt),
            retitle(note, "three lights"),
            *[dots[id].animate.scale(1.45).set_fill(color) for id, color, _label in names],
            *[FadeIn(label) for _id, _color, label in names],
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )
        self.wait(0.7)
        self.play(retitle(note, "turn to fit"), run_time=frames(12))
        self.wait(0.45)
        self.play(
            *[dots[id].animate.move_to(pt(landed, world[id])) for id in dots],
            *[
                label.animate.move_to(
                    margin_label(id, pt(landed, world[id]), color, half).get_center()
                )
                for id, color, label in names
            ],
            run_time=frames(42),
            rate_func=rf.ease_in_out_cubic,
        )

        light = dots[TARGET]
        label = margin_label(TARGET, light.get_center(), GREEN, half, 20, "left")
        self.bring_to_front(light)
        self.play(
            light.animate.set_fill(GREEN).scale(1.8),
            FadeIn(label),
            reading(counter, f"{x},{y}", size, where),
            retitle(note, "light 2026"),
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )
        self.wait(1.6)
