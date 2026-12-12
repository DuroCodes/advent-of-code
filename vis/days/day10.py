from dataclasses import dataclass
import heapq
from collections import deque
from pathlib import Path
from typing import Any

import numpy as np
from manim import (
    RIGHT,
    UP,
    Dot,
    FadeIn,
    FadeOut,
    FadeTransform,
    Mobject,
    RoundedRectangle,
    Scene,
    Square,
    Text,
    Transform,
    Triangle,
    UpdateFromAlphaFunc,
    VGroup,
    VMobject,
    config,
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
    TRACK,
    chime,
    fit,
    frame,
    text,
)

Pos = tuple[int, int]
State = tuple[Pos, ...]

INPUT = Path(__file__).resolve().parents[2] / "2026" / "input" / "day10.txt"
DIRS: tuple[tuple[int, int, str], ...] = (
    (-1, 0, "U"),
    (1, 0, "D"),
    (0, -1, "L"),
    (0, 1, "R"),
)
ROBOT_COLORS = (
    COLORS["b"],
    COLORS["y"],
    COLORS["r"],
    COLORS["v"],
    COLORS["o"],
)
MID_Y = (BAND_TOP + BAND_BOTTOM) / 2


@dataclass
class RegionView:
    rows: int
    cols: int
    cx: float
    cy: float
    cell: float
    robots: list[Pos]
    shelters: set[Pos]
    shelter_boxes: dict[Pos, Square]
    dots: list[Dot]
    trails: list[VMobject]
    group: VGroup


def frames(n: int) -> float:
    return n / config.frame_rate


def parse(raw: str) -> list[list[str]]:
    return [block.splitlines() for block in raw.strip().split("\n\n")]


def find_tiles(lines: list[str], ch: str) -> list[Pos]:
    return [(r, c) for r, row in enumerate(lines) for c, tile in enumerate(row) if tile == ch]


def shelter_dists(lines: list[str]) -> list[list[int]]:
    rows, cols = len(lines), len(lines[0])
    shelters = find_tiles(lines, "S")
    dist = [[10**9] * cols for _ in range(rows)]
    queue = deque(shelters)

    for r, c in shelters:
        dist[r][c] = 0

    while queue:
        r, c = queue.popleft()
        for dr, dc, _ in DIRS:
            nr, nc = r + dr, c + dc
            if (
                0 <= nr < rows
                and 0 <= nc < cols
                and lines[nr][nc] != "#"
                and dist[nr][nc] > dist[r][c] + 1
            ):
                dist[nr][nc] = dist[r][c] + 1
                queue.append((nr, nc))

    return dist


def solve_part1_paths(lines: list[str]) -> list[list[Pos]]:
    rows, cols = len(lines), len(lines[0])
    robots = find_tiles(lines, "@")
    paths: list[list[Pos]] = []

    for start in robots:
        queue = deque([start])
        parent: dict[Pos, Pos | None] = {start: None}
        goal: Pos | None = None

        while queue:
            r, c = queue.popleft()
            if lines[r][c] == "S":
                goal = (r, c)
                break

            for dr, dc, _ in DIRS:
                nr, nc = r + dr, c + dc
                nxt = (nr, nc)
                if 0 <= nr < rows and 0 <= nc < cols and lines[nr][nc] != "#" and nxt not in parent:
                    parent[nxt] = (r, c)
                    queue.append(nxt)

        path: list[Pos] = []
        cur = goal
        while cur is not None:
            path.append(cur)
            cur = parent[cur]

        paths.append(list(reversed(path)))

    return paths


def solve_part2_trace(lines: list[str]) -> tuple[list[State], list[str]]:
    robots: State = tuple(find_tiles(lines, "@"))
    shelters = set(find_tiles(lines, "S"))
    dist = shelter_dists(lines)

    def heuristic(pos: State) -> int:
        return max(dist[r][c] for r, c in pos)

    pq: list[tuple[int, int, State]] = [(heuristic(robots), 0, robots)]
    best: dict[State, int] = {robots: 0}
    parent: dict[State, tuple[State, str] | None] = {robots: None}

    while pq:
        _, g, pos = heapq.heappop(pq)
        if g > best[pos]:
            continue

        if all(p in shelters for p in pos):
            states: list[State] = [pos]
            moves: list[str] = []
            cur = pos
            link = parent[cur]
            while link is not None:
                prev, dch = link
                moves.append(dch)
                states.append(prev)
                cur = prev
                link = parent[cur]
            states.reverse()
            moves.reverse()
            return states, moves

        for dr, dc, dch in DIRS:
            nxt: State = tuple(
                (r + dr, c + dc) if lines[r + dr][c + dc] != "#" else (r, c) for r, c in pos
            )
            if nxt != pos and g + 1 < best.get(nxt, 10**9):
                best[nxt] = g + 1
                parent[nxt] = (pos, dch)
                heapq.heappush(pq, (g + 1 + heuristic(nxt), g + 1, nxt))

    raise RuntimeError("no broadcast path found")


def cell_pt(
    r: float,
    c: float,
    rows: int,
    cols: int,
    cx: float,
    cy: float,
    cell: float,
) -> np.ndarray[Any, Any]:
    return np.array(
        [
            cx + (c - (cols - 1) / 2) * cell,
            cy - (r - (rows - 1) / 2) * cell,
            0.0,
        ]
    )


def wall_mob(lines: list[str], cx: float, cy: float, cell: float) -> VMobject:
    rows, cols = len(lines), len(lines[0])
    mob = VMobject()

    for r in range(rows):
        for c in range(cols):
            if lines[r][c] != "#":
                continue

            p = cell_pt(r, c, rows, cols, cx, cy, cell)
            linked = False

            if c + 1 < cols and lines[r][c + 1] == "#":
                mob.start_new_path(p)
                mob.add_line_to(cell_pt(r, c + 1, rows, cols, cx, cy, cell))
                linked = True

            if r + 1 < rows and lines[r + 1][c] == "#":
                mob.start_new_path(p)
                mob.add_line_to(cell_pt(r + 1, c, rows, cols, cx, cy, cell))
                linked = True

            if not linked:
                has_prev = (c > 0 and lines[r][c - 1] == "#") or (r > 0 and lines[r - 1][c] == "#")
                if not has_prev:
                    arm = cell * 0.25
                    mob.start_new_path(p + np.array([-arm, 0.0, 0.0]))
                    mob.add_line_to(p + np.array([arm, 0.0, 0.0]))
                    mob.start_new_path(p + np.array([0.0, -arm, 0.0]))
                    mob.add_line_to(p + np.array([0.0, arm, 0.0]))

    width = max(1.1, min(2.8, cell * 22))
    mob.set_stroke(color=MUTED, width=width, opacity=0.5)
    mob.set_z_index(1)

    return mob


def build_region(lines: list[str], cx: float, cy: float, cell: float) -> RegionView:
    rows, cols = len(lines), len(lines[0])
    robots = find_tiles(lines, "@")
    shelters = find_tiles(lines, "S")
    walls = wall_mob(lines, cx, cy, cell)

    shelter_boxes: dict[Pos, Square] = {}
    s_side = max(0.03, cell * 0.74)
    s_stroke = max(1.1, min(2.2, cell * 18))

    for s_pos in shelters:
        sq = Square(
            side_length=s_side,
            stroke_color=GREEN,
            stroke_width=s_stroke,
            stroke_opacity=0.85,
            fill_color=GREEN,
            fill_opacity=0.0,
        )
        sq.move_to(cell_pt(s_pos[0], s_pos[1], rows, cols, cx, cy, cell))
        sq.set_z_index(2)
        shelter_boxes[s_pos] = sq

    dot_r = max(0.022, cell * 0.34)
    trail_w = max(1.1, min(3.0, cell * 24))
    dots: list[Dot] = []
    trails: list[VMobject] = []

    for i, (r, c) in enumerate(robots):
        col = ROBOT_COLORS[i % len(ROBOT_COLORS)]
        pt = cell_pt(r, c, rows, cols, cx, cy, cell)
        dot = Dot(pt, radius=dot_r, color=col)
        dot.set_z_index(4)
        dots.append(dot)

        trail = VMobject()
        trail.set_stroke(color=col, width=trail_w, opacity=0.8)
        trail.set_z_index(3)
        trails.append(trail)

    group = VGroup(walls, *shelter_boxes.values(), *trails, *dots)

    return RegionView(
        rows=rows,
        cols=cols,
        cx=cx,
        cy=cy,
        cell=cell,
        robots=robots,
        shelters=set(shelters),
        shelter_boxes=shelter_boxes,
        dots=dots,
        trails=trails,
        group=group,
    )


def set_trail(trail: VMobject, pts: list[np.ndarray[Any, Any]]) -> None:
    trail.clear_points()
    if len(pts) < 2:
        return

    trail.start_new_path(pts[0])
    for pt in pts[1:]:
        trail.add_line_to(pt)


def path_pts_at(path: list[Pos], k_float: float, reg: RegionView) -> list[np.ndarray[Any, Any]]:
    n = len(path)
    k = max(0.0, min(float(n - 1), k_float))
    idx = min(int(k), n - 1)
    frac = k - idx

    pts = [cell_pt(r, c, reg.rows, reg.cols, reg.cx, reg.cy, reg.cell) for r, c in path[: idx + 1]]

    if idx < n - 1 and frac > 0.0:
        r1, c1 = path[idx]
        r2, c2 = path[idx + 1]
        tr = r1 + (r2 - r1) * frac
        tc = c1 + (c2 - c1) * frac
        pts.append(cell_pt(tr, tc, reg.rows, reg.cols, reg.cx, reg.cy, reg.cell))

    return pts


def update_shelters(reg: RegionView, occupied: set[Pos]) -> None:
    for s_pos, sq in reg.shelter_boxes.items():
        if s_pos in occupied:
            sq.set_fill(GREEN, opacity=0.38)
            sq.set_stroke(GREEN, opacity=1.0)
        else:
            sq.set_fill(GREEN, opacity=0.0)
            sq.set_stroke(GREEN, opacity=0.85)


def make_dpad(y: float) -> tuple[dict[str, tuple[RoundedRectangle, Triangle]], VGroup]:
    keys = (("L", np.pi / 2), ("U", 0.0), ("D", np.pi), ("R", -np.pi / 2))
    chips: dict[str, tuple[RoundedRectangle, Triangle]] = {}
    group = VGroup()

    for key, angle in keys:
        box = RoundedRectangle(
            width=0.56,
            height=0.36,
            corner_radius=0.08,
            stroke_color=TRACK,
            stroke_width=1.6,
            fill_color=GREEN,
            fill_opacity=0.0,
        )
        arrow = Triangle(stroke_width=0, fill_color=MUTED, fill_opacity=1.0)
        arrow.scale(0.095).rotate(angle).move_to(box)
        chips[key] = (box, arrow)
        group.add(VGroup(box, arrow))

    group.arrange(buff=0.14)
    group.move_to((0.0, y, 0.0))

    return chips, group


def light_dpad(
    chips: dict[str, tuple[RoundedRectangle, Triangle]],
    active_key: str | None,
) -> None:
    for key, (box, arrow) in chips.items():
        if key == active_key:
            box.set_stroke(GREEN, width=2.2)
            box.set_fill(GREEN, opacity=0.22)
            arrow.set_fill(INK, opacity=1.0)
        else:
            box.set_stroke(TRACK, width=1.6)
            box.set_fill(GREEN, opacity=0.0)
            arrow.set_fill(MUTED, opacity=1.0)


def make_product_bar(
    values: list[int],
    revealed: int,
    active_idx: int | None,
    y: float,
) -> VGroup:
    group = VGroup()

    for i, val in enumerate(values):
        if i > 0:
            group.add(text("×", 18, MUTED))

        shown = i < revealed
        token = str(val) if shown else "?"
        col = GREEN if i == active_idx else (INK if shown else MUTED)
        group.add(text(token, 20, col, weight="MEDIUM"))

    group.arrange(RIGHT, buff=0.10)
    fit(group, config.frame_width - 0.5)
    group.move_to((0.0, y, 0.0))

    return group


def snap(counter: Mobject, body: str, size: float, where: np.ndarray[Any, Any]) -> None:
    shown = text(body, size, weight="MEDIUM")
    fit(shown, config.frame_width - 0.55)
    shown.move_to(where)
    counter.become(shown)


def reading(counter: Mobject, body: str, size: float, where: np.ndarray[Any, Any]) -> Transform:
    shown = text(body, size, weight="MEDIUM")
    fit(shown, config.frame_width - 0.55)
    shown.move_to(where)

    return Transform(counter, shown)


def counter_lerp(
    counter: Mobject,
    lo: int,
    hi: int,
    size: float,
    where: np.ndarray[Any, Any],
) -> UpdateFromAlphaFunc:
    def update(mob: Mobject, alpha: float) -> None:
        snap(mob, str(round(lo + (hi - lo) * alpha)), size, where)

    return UpdateFromAlphaFunc(counter, update)


def formula_text(body: str, y: float, color: str = INK) -> Text:
    shown = text(body, 22, color, weight="MEDIUM")
    fit(shown, config.frame_width - 0.55)
    shown.move_to((0.0, y, 0.0))

    return shown


def say(body: str) -> Text:
    shown = text(body, 18, MUTED)
    fit(shown, config.frame_width - 0.6)
    shown.move_to((0.0, NOTE_Y, 0.0))

    return shown


class Day(Scene):
    def construct(self) -> None:
        regions = parse(INPUT.read_text())
        p1_paths = [solve_part1_paths(lines) for lines in regions]
        p2_traces = [solve_part2_trace(lines) for lines in regions]

        p1_counts = [sum(len(p) - 1 for p in paths) for paths in p1_paths]
        p2_counts = [len(moves) for _, moves in p2_traces]

        p1_answer = 1
        for v in p1_counts:
            p1_answer *= v

        p2_answer = 1
        for v in p2_counts:
            p2_answer *= v

        header, counter, caption = frame("Day 10", "Icy Expanse")
        size = counter.font_size
        where = counter.get_center()
        avail_w = config.frame_width - 0.55
        bar_y = -1.26
        sum_y = -0.74

        note = say("sum each robot's moves")
        bar = make_product_bar(p1_counts, 0, None, bar_y)

        chime(self, 0, 0, 1, 26)
        self.play(
            FadeIn(header, shift=0.1 * UP),
            FadeIn(caption),
            FadeIn(counter),
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )

        r1_lines = regions[0]
        r1_cell = min(avail_w / len(r1_lines[0]), 1.25 / len(r1_lines))
        reg1 = build_region(r1_lines, 0.0, 0.48, r1_cell)
        sum_mob = formula_text("0", sum_y, MUTED)

        chime(self, 1, 0, 1, 32)
        self.play(
            FadeIn(reg1.group),
            FadeIn(sum_mob),
            FadeIn(bar),
            FadeIn(note),
            run_time=frames(16),
            rate_func=rf.ease_out_cubic,
        )

        r1_paths = p1_paths[0]
        r1_terms: list[int] = []
        running_sum = 0
        occupied: set[Pos] = set()

        for i, path in enumerate(r1_paths):
            steps = len(path) - 1
            base_sum = running_sum

            def anim_single(
                _mob: Mobject,
                alpha: float,
                idx: int = i,
                p: list[Pos] = path,
                n: int = steps,
            ) -> None:
                pts = path_pts_at(p, alpha * n, reg1)
                set_trail(reg1.trails[idx], pts)
                reg1.dots[idx].move_to(pts[-1])

            def anim_sum_line(
                mob: Mobject,
                alpha: float,
                prev_terms: list[int] = list(r1_terms),
                n: int = steps,
                base: int = base_sum,
            ) -> None:
                cur = round(alpha * n)
                lhs = " + ".join([*(str(t) for t in prev_terms), str(cur)])
                mob.become(formula_text(f"{lhs} = {base + cur}", sum_y))

            self.play(
                UpdateFromAlphaFunc(reg1.group, anim_single),
                UpdateFromAlphaFunc(sum_mob, anim_sum_line),
                counter_lerp(counter, base_sum, base_sum + steps, size, where),
                run_time=max(0.45, steps * 0.03),
                rate_func=rf.linear,
            )
            r1_terms.append(steps)
            running_sum += steps
            occupied.add(path[-1])
            update_shelters(reg1, occupied)
            chime(self, i, 0, len(r1_paths) - 1, 24)

        next_bar = make_product_bar(p1_counts, 1, 0, bar_y)
        self.play(
            FadeTransform(bar, next_bar),
            run_time=frames(8),
            rate_func=rf.ease_out_cubic,
        )
        bar = next_bar
        self.wait(0.35)

        stack_w = 3.20
        stack_specs: list[tuple[int, list[str], float, float]] = []
        for idx in (1, 2, 3):
            lines = regions[idx]
            c = stack_w / len(lines[0])
            h = len(lines) * c
            stack_specs.append((idx, lines, c, h))

        gap = 0.22
        total_h = sum(h for _, _, _, h in stack_specs) + gap * 2
        top_y = 0.22 + total_h / 2

        stack_regs: list[tuple[int, RegionView]] = []
        stack_badges: list[Text] = []
        cur_y = top_y

        for idx, lines, c, h in stack_specs:
            cy = cur_y - h / 2
            reg = build_region(lines, 0.0, cy, c)
            stack_regs.append((idx, reg))
            badge = text("0", 14, MUTED, weight="MEDIUM")
            badge.next_to(reg.group, direction=RIGHT, buff=0.14)
            stack_badges.append(badge)
            cur_y -= h + gap

        stack_regs_group = VGroup(*(reg.group for _, reg in stack_regs))
        stack_badges_group = VGroup(*stack_badges)
        stack_group = VGroup(stack_regs_group, stack_badges_group)

        self.play(
            FadeOut(reg1.group),
            FadeOut(sum_mob),
            FadeIn(stack_group),
            Transform(note, say("multiply each region's total")),
            run_time=frames(12),
            rate_func=rf.ease_out_cubic,
        )

        p1_prod_before = p1_counts[0]
        p1_prod_after = p1_counts[0] * p1_counts[1] * p1_counts[2] * p1_counts[3]

        def anim_stack_p1(_mob: Mobject, alpha: float) -> None:
            for idx, reg in stack_regs:
                paths = p1_paths[idx]
                occ: set[Pos] = set()
                for k, path in enumerate(paths):
                    n = len(path) - 1
                    pts = path_pts_at(path, alpha * n, reg)
                    set_trail(reg.trails[k], pts)
                    reg.dots[k].move_to(pts[-1])
                    if alpha >= 0.999:
                        occ.add(path[-1])
                update_shelters(reg, occ)

        def anim_stack_p1_badges(_mob: Mobject, alpha: float) -> None:
            for j, (idx, reg) in enumerate(stack_regs):
                val = round(p1_counts[idx] * alpha)
                col = GREEN if alpha >= 0.999 else MUTED
                lbl = text(str(val), 14, col, weight="MEDIUM")
                lbl.next_to(reg.group, direction=RIGHT, buff=0.14)
                stack_badges[j].become(lbl)

        chime(self, 0, 0, 1, 22)
        self.play(
            UpdateFromAlphaFunc(stack_regs_group, anim_stack_p1),
            UpdateFromAlphaFunc(stack_badges_group, anim_stack_p1_badges),
            counter_lerp(counter, p1_prod_before, p1_prod_after, size, where),
            run_time=1.4,
            rate_func=rf.ease_in_out_cubic,
        )
        chime(self, 1, 0, 1, 35)
        next_bar = make_product_bar(p1_counts, 4, None, bar_y)
        self.play(
            FadeTransform(bar, next_bar),
            run_time=frames(8),
            rate_func=rf.ease_out_cubic,
        )
        bar = next_bar
        self.wait(0.25)

        r5_lines = regions[4]
        r5_cell = min(3.75 / len(r5_lines[0]), 1.72 / len(r5_lines))
        reg5 = build_region(r5_lines, 0.0, 0.50, r5_cell)
        sum5_mob = formula_text("0 + 0 = 0", sum_y, MUTED)

        self.play(
            FadeOut(stack_group),
            FadeIn(reg5.group),
            FadeIn(sum5_mob),
            Transform(note, say("sum of both robots")),
            run_time=frames(12),
            rate_func=rf.ease_out_cubic,
        )

        r5_paths = p1_paths[4]
        r5_lens = [len(p) - 1 for p in r5_paths]

        def anim_r5_p1(_mob: Mobject, alpha: float) -> None:
            occ: set[Pos] = set()
            for k, path in enumerate(r5_paths):
                n = len(path) - 1
                pts = path_pts_at(path, alpha * n, reg5)
                set_trail(reg5.trails[k], pts)
                reg5.dots[k].move_to(pts[-1])
                if alpha >= 0.999:
                    occ.add(path[-1])
            update_shelters(reg5, occ)

        def anim_r5_sum(mob: Mobject, alpha: float) -> None:
            d0 = round(r5_lens[0] * alpha)
            d1 = round(r5_lens[1] * alpha)
            mob.become(formula_text(f"{d0} + {d1} = {d0 + d1}", sum_y))

        self.play(
            UpdateFromAlphaFunc(reg5.group, anim_r5_p1),
            UpdateFromAlphaFunc(sum5_mob, anim_r5_sum),
            counter_lerp(counter, p1_prod_after, p1_answer, size, where),
            run_time=2.0,
            rate_func=rf.ease_in_out_cubic,
        )
        chime(self, 1, 0, 1, 70)
        next_bar = make_product_bar(p1_counts, 5, 4, bar_y)
        self.play(
            FadeTransform(bar, next_bar),
            reading(counter, str(p1_answer), size, where),
            Transform(note, say("product of region sums")),
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )
        bar = next_bar
        self.wait(0.85)

        nxt_cap = text("part 2", caption.font_size, MUTED).move_to(caption)
        reg1_p2 = build_region(r1_lines, 0.0, 0.48, r1_cell)
        dpad_chips, dpad_group = make_dpad(sum_y)
        bar2 = make_product_bar(p2_counts, 0, None, bar_y)

        self.play(
            FadeOut(reg5.group),
            FadeOut(sum5_mob),
            FadeTransform(bar, bar2),
            Transform(caption, nxt_cap),
            Transform(note, say("one signal moves all")),
            reading(counter, "0", size, where),
            FadeIn(reg1_p2.group),
            FadeIn(dpad_group),
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )
        bar = bar2

        r1_states, r1_moves = p2_traces[0]
        r1_histories: list[list[Pos]] = [[r1_states[0][k]] for k in range(len(reg1_p2.robots))]

        for step_i, dch in enumerate(r1_moves):
            prev_s = r1_states[step_i]
            nxt_s = r1_states[step_i + 1]
            light_dpad(dpad_chips, dch)

            def anim_bcast_step(
                _mob: Mobject,
                alpha: float,
                ps: State = prev_s,
                ns: State = nxt_s,
            ) -> None:
                for k in range(len(reg1_p2.robots)):
                    r0, c0 = ps[k]
                    r1, c1 = ns[k]
                    rr = r0 + (r1 - r0) * alpha
                    cc = c0 + (c1 - c0) * alpha
                    pt = cell_pt(
                        rr, cc, reg1_p2.rows, reg1_p2.cols, reg1_p2.cx, reg1_p2.cy, reg1_p2.cell
                    )
                    pts = [
                        cell_pt(
                            pr, pc, reg1_p2.rows, reg1_p2.cols, reg1_p2.cx, reg1_p2.cy, reg1_p2.cell
                        )
                        for pr, pc in r1_histories[k]
                    ] + [pt]
                    set_trail(reg1_p2.trails[k], pts)
                    reg1_p2.dots[k].move_to(pt)

            if step_i % 3 == 0 or step_i == len(r1_moves) - 1:
                chime(self, step_i, 0, len(r1_moves) - 1, 16)

            self.play(
                UpdateFromAlphaFunc(reg1_p2.group, anim_bcast_step),
                run_time=frames(4),
                rate_func=rf.linear,
            )

            for k in range(len(reg1_p2.robots)):
                r1_histories[k].append(nxt_s[k])

            update_shelters(reg1_p2, set(nxt_s))
            snap(counter, str(step_i + 1), size, where)

        light_dpad(dpad_chips, None)
        chime(self, 1, 0, 1, 45)
        next_bar = make_product_bar(p2_counts, 1, 0, bar_y)
        self.play(
            FadeTransform(bar, next_bar),
            run_time=frames(8),
            rate_func=rf.ease_out_cubic,
        )
        bar = next_bar
        self.wait(0.35)

        r2_lines = regions[1]
        r2_cell = min(avail_w / len(r2_lines[0]), 0.85 / len(r2_lines))
        reg2_p2 = build_region(r2_lines, 0.0, 0.42, r2_cell)
        r2_states, r2_moves = p2_traces[1]
        r2_pts = [
            [
                cell_pt(
                    s[k][0],
                    s[k][1],
                    reg2_p2.rows,
                    reg2_p2.cols,
                    reg2_p2.cx,
                    reg2_p2.cy,
                    reg2_p2.cell,
                )
                for s in r2_states
            ]
            for k in range(len(reg2_p2.robots))
        ]

        self.play(
            FadeOut(reg1_p2.group),
            FadeIn(reg2_p2.group),
            Transform(note, say("12 robots move together")),
            run_time=frames(12),
            rate_func=rf.ease_out_cubic,
        )

        def anim_r2_p2(_mob: Mobject, alpha: float) -> None:
            n_moves = len(r2_moves)
            t_float = alpha * n_moves
            t_idx = min(int(t_float), n_moves)
            frac = t_float - t_idx

            occ: set[Pos] = set()
            for k in range(len(reg2_p2.robots)):
                pts = r2_pts[k][: t_idx + 1]
                if t_idx < n_moves and frac > 0.0:
                    p0 = r2_pts[k][t_idx]
                    p1 = r2_pts[k][t_idx + 1]
                    pts = pts + [p0 + (p1 - p0) * frac]
                set_trail(reg2_p2.trails[k], pts)
                reg2_p2.dots[k].move_to(pts[-1])
                if t_idx == n_moves:
                    occ.add(r2_states[-1][k])
                elif frac == 0.0:
                    occ.add(r2_states[t_idx][k])

            update_shelters(reg2_p2, occ)

        def anim_r2_dpad(_mob: Mobject, alpha: float) -> None:
            n_moves = len(r2_moves)
            t_idx = min(int(alpha * n_moves), n_moves)
            light_dpad(dpad_chips, r2_moves[t_idx] if t_idx < n_moves else None)

        p2_after_r2 = p2_counts[0] * p2_counts[1]
        p2_after_r4 = p2_after_r2 * p2_counts[2] * p2_counts[3]

        chime(self, 0, 0, 1, 22)
        self.play(
            UpdateFromAlphaFunc(reg2_p2.group, anim_r2_p2),
            UpdateFromAlphaFunc(dpad_group, anim_r2_dpad),
            counter_lerp(counter, p2_counts[0], p2_after_r2, size, where),
            run_time=1.9,
            rate_func=rf.linear,
        )
        light_dpad(dpad_chips, None)
        chime(self, 1, 0, 1, 35)
        next_bar = make_product_bar(p2_counts, 4, None, bar_y)
        self.play(
            FadeTransform(bar, next_bar),
            counter_lerp(counter, p2_after_r2, p2_after_r4, size, where),
            Transform(note, say("regions 3 & 4")),
            run_time=frames(18),
            rate_func=rf.ease_out_cubic,
        )
        bar = next_bar
        self.wait(0.25)

        reg5_p2 = build_region(r5_lines, 0.0, 0.50, r5_cell)
        r5_states, r5_moves = p2_traces[4]
        r5_pts = [
            [
                cell_pt(
                    s[k][0],
                    s[k][1],
                    reg5_p2.rows,
                    reg5_p2.cols,
                    reg5_p2.cx,
                    reg5_p2.cy,
                    reg5_p2.cell,
                )
                for s in r5_states
            ]
            for k in range(len(reg5_p2.robots))
        ]

        self.play(
            FadeOut(reg2_p2.group),
            FadeIn(reg5_p2.group),
            Transform(note, say("516 broadcast steps")),
            run_time=frames(12),
            rate_func=rf.ease_out_cubic,
        )

        def anim_r5_p2(_mob: Mobject, alpha: float) -> None:
            n_moves = len(r5_moves)
            t_float = alpha * n_moves
            t_idx = min(int(t_float), n_moves)
            frac = t_float - t_idx

            occ: set[Pos] = set()
            for k in range(len(reg5_p2.robots)):
                pts = r5_pts[k][: t_idx + 1]
                if t_idx < n_moves and frac > 0.0:
                    p0 = r5_pts[k][t_idx]
                    p1 = r5_pts[k][t_idx + 1]
                    pts = pts + [p0 + (p1 - p0) * frac]
                set_trail(reg5_p2.trails[k], pts)
                reg5_p2.dots[k].move_to(pts[-1])
                if t_idx == n_moves:
                    occ.add(r5_states[-1][k])
                elif frac == 0.0:
                    occ.add(r5_states[t_idx][k])

            update_shelters(reg5_p2, occ)

        def anim_r5_dpad(_mob: Mobject, alpha: float) -> None:
            n_moves = len(r5_moves)
            t_idx = min(int(alpha * n_moves), n_moves)
            light_dpad(dpad_chips, r5_moves[t_idx] if t_idx < n_moves else None)

        self.play(
            UpdateFromAlphaFunc(reg5_p2.group, anim_r5_p2),
            UpdateFromAlphaFunc(dpad_group, anim_r5_dpad),
            counter_lerp(counter, p2_after_r4, p2_answer, size, where),
            run_time=2.8,
            rate_func=rf.linear,
        )
        light_dpad(dpad_chips, None)
        chime(self, 1, 0, 1, 70)
        next_bar = make_product_bar(p2_counts, 5, 4, bar_y)
        self.play(
            FadeTransform(bar, next_bar),
            reading(counter, str(p2_answer), size, where),
            Transform(note, say("product of region steps")),
            run_time=frames(16),
            rate_func=rf.ease_out_cubic,
        )
        self.wait(1.4)
