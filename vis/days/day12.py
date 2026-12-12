from collections import deque
import heapq
import math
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
    Line,
    Mobject,
    Rectangle,
    RoundedRectangle,
    Scene,
    Square,
    Text,
    Transform,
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
    pace,
    text,
)

Pos = tuple[int, int]
Matrix = list[list[int | None]]
PathStep = tuple[int, int, int, int]

INPUT = Path(__file__).resolve().parents[2] / "2026" / "input" / "day12.txt"
DIRS: tuple[tuple[int, int, int], ...] = ((-1, 0, 1), (1, 0, 0), (0, -1, 3), (0, 1, 2))
MID_Y = (BAND_TOP + BAND_BOTTOM) / 2


def frames(n: int) -> float:
    return n / config.frame_rate


def parse(raw: str) -> dict[str, tuple[list[str], list[str]]]:
    rooms: dict[str, tuple[list[str], list[str]]] = {}
    for block in raw.split("Room ")[1:]:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        name = lines[0][1]
        body = lines[1:]
        n = len(body) // 2
        rooms[name] = (body[:n], body[n:])
    return rooms


def door_coords(n: int) -> tuple[Pos, ...]:
    m = n // 2
    return ((0, m), (n - 1, m), (m, 0), (m, n - 1))


def bfs_paths(mun: list[str]) -> tuple[Matrix, dict[tuple[int, int], list[Pos]]]:
    n = len(mun)
    ports = door_coords(n)
    mat: Matrix = [[None] * 4 for _ in range(4)]
    paths: dict[tuple[int, int], list[Pos]] = {}

    for pi, start in enumerate(ports):
        queue = deque([start])
        parent: dict[Pos, Pos | None] = {start: None}

        while queue:
            r, c = queue.popleft()
            for dr, dc, _ in DIRS:
                nr, nc = r + dr, c + dc
                nxt = (nr, nc)
                if (
                    0 <= nr < n
                    and 0 <= nc < n
                    and mun[nr][nc] == "."
                    and nxt not in parent
                ):
                    parent[nxt] = (r, c)
                    queue.append(nxt)

        for pj, end in enumerate(ports):
            if pi == pj or end not in parent:
                continue
            trail: list[Pos] = []
            cur: Pos | None = end
            while cur is not None:
                trail.append(cur)
                cur = parent[cur]
            trail.reverse()
            mat[pi][pj] = len(trail) - 1
            paths[(pi, pj)] = trail

    return mat, paths


def solve_room(
    rec: list[str],
    dists: dict[str, Matrix],
    p_start: int,
) -> tuple[list[int | None], list[list[PathStep]]]:
    n = len(rec)
    ports = door_coords(n)
    targets = [(ports[p][0], ports[p][1], p) for p in range(4)]
    sr, sc, sp = targets[p_start]
    start = (sr, sc, sp)

    best: dict[tuple[int, int, int], int] = {start: 0}
    parent: dict[tuple[int, int, int], tuple[tuple[int, int, int], int] | None] = {
        start: None
    }
    pq: list[tuple[int, tuple[int, int, int]]] = [(0, start)]
    found: list[int | None] = [None] * 4
    end_link: list[tuple[tuple[int, int, int], int] | None] = [None] * 4

    while pq:
        cd, node = heapq.heappop(pq)
        if cd > best[node]:
            continue
        r, c, p_in = node
        mat = dists[rec[r][c]][p_in]

        for p_out in range(4):
            w = mat[p_out]
            if w is None:
                continue

            if (r, c, p_out) in targets:
                ti = targets.index((r, c, p_out))
                cur_best = found[ti]
                if cur_best is None or cd + w < cur_best:
                    found[ti] = cd + w
                    end_link[ti] = (node, p_out)

            dr, dc, next_in = DIRS[p_out]
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n:
                nxt = (nr, nc, next_in)
                if cd + w + 1 < best.get(nxt, 10**20):
                    best[nxt] = cd + w + 1
                    parent[nxt] = (node, p_out)
                    heapq.heappush(pq, (cd + w + 1, nxt))

    room_paths: list[list[PathStep]] = [[] for _ in range(4)]
    for ti in range(4):
        if ti == p_start:
            continue
        link = end_link[ti]
        if link is None:
            continue
        steps: list[PathStep] = []
        cur, pout = link
        while True:
            steps.append((cur[0], cur[1], cur[2], pout))
            plink = parent[cur]
            if plink is None:
                break
            cur, pout = plink
        steps.reverse()
        room_paths[ti] = steps

    return found, room_paths


def mono(body: str, size: float, color: str = INK) -> Text:
    return Text(
        body,
        font="Menlo",
        font_size=size,
        weight="MEDIUM",
        disable_ligatures=True,
        color=color,
    )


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


def say(body: str) -> Text:
    shown = text(body, 18, MUTED)
    fit(shown, config.frame_width - 0.6)
    shown.move_to((0.0, NOTE_Y, 0.0))

    return shown


def cell_pt(
    r: float,
    c: float,
    n: int,
    cx: float,
    cy: float,
    cell: float,
) -> np.ndarray[Any, Any]:
    return np.array(
        [
            cx + (c - (n - 1) / 2) * cell,
            cy - (r - (n - 1) / 2) * cell,
            0.0,
        ]
    )


def wall_mob(grid: list[str], cx: float, cy: float, cell: float) -> VMobject:
    n = len(grid)
    mob = VMobject()

    for r in range(n):
        for c in range(n):
            if grid[r][c] != "#":
                continue

            p = cell_pt(r, c, n, cx, cy, cell)
            linked = False
            if c + 1 < n and grid[r][c + 1] == "#":
                mob.start_new_path(p)
                mob.add_line_to(cell_pt(r, c + 1, n, cx, cy, cell))
                linked = True
            if r + 1 < n and grid[r + 1][c] == "#":
                mob.start_new_path(p)
                mob.add_line_to(cell_pt(r + 1, c, n, cx, cy, cell))
                linked = True
            if not linked:
                has_prev = (c > 0 and grid[r][c - 1] == "#") or (
                    r > 0 and grid[r - 1][c] == "#"
                )
                if not has_prev:
                    arm = cell * 0.25
                    mob.start_new_path(p + np.array([-arm, 0.0, 0.0]))
                    mob.add_line_to(p + np.array([arm, 0.0, 0.0]))
                    mob.start_new_path(p + np.array([0.0, -arm, 0.0]))
                    mob.add_line_to(p + np.array([0.0, arm, 0.0]))

    mob.set_stroke(color=MUTED, width=max(1.2, min(2.8, cell * 18)), opacity=0.55)
    mob.set_z_index(1)
    return mob


def build_port_node(
    mat: Matrix,
    cx: float,
    cy: float,
    side: float,
    stroke_w: float = 2.0,
) -> VGroup:
    box = Square(
        side_length=side,
        stroke_color=TRACK,
        stroke_width=1.6,
        fill_color=TRACK,
        fill_opacity=0.14,
    ).move_to((cx, cy, 0.0))

    m = side / 2
    pts = [
        np.array([cx, cy + m, 0.0]),
        np.array([cx, cy - m, 0.0]),
        np.array([cx - m, cy, 0.0]),
        np.array([cx + m, cy, 0.0]),
    ]
    dots = VGroup(*(Dot(p, radius=max(0.025, side * 0.05), color=GREEN) for p in pts))
    edges = VGroup()

    for i in range(4):
        for j in range(i + 1, 4):
            if mat[i][j] is not None:
                edges.add(Line(pts[i], pts[j], stroke_color=COLORS["b"], stroke_width=stroke_w))

    return VGroup(box, edges, dots)


def build_t_grid(
    t_rec: list[str],
    lvl0_mats: dict[str, Matrix],
    path: list[PathStep],
    cx: float,
    cy: float,
    size: float,
) -> tuple[VGroup, VGroup, VMobject]:
    n = len(t_rec)
    cell = size / n
    path_coords = {(r, c) for r, c, _, _ in path}

    bg_boxes = VMobject()
    bg_wires = VMobject()
    path_boxes = VGroup()
    t_highlight = VMobject()

    half = cell / 2
    for r in range(n):
        for c in range(n):
            rx = cx + (c - (n - 1) / 2) * cell
            ry = cy - (r - (n - 1) / 2) * cell

            corners = [
                np.array([rx - half, ry - half, 0.0]),
                np.array([rx + half, ry - half, 0.0]),
                np.array([rx + half, ry + half, 0.0]),
                np.array([rx - half, ry + half, 0.0]),
            ]
            bg_boxes.start_new_path(corners[0])
            for pt in (*corners[1:], corners[0]):
                bg_boxes.add_line_to(pt)

            mat = lvl0_mats[t_rec[r][c]]
            ports = [
                np.array([rx, ry + half, 0.0]),
                np.array([rx, ry - half, 0.0]),
                np.array([rx - half, ry, 0.0]),
                np.array([rx + half, ry, 0.0]),
            ]
            for i in range(4):
                for j in range(i + 1, 4):
                    if mat[i][j] is not None:
                        bg_wires.start_new_path(ports[i])
                        bg_wires.add_line_to(ports[j])

            if (r, c) in path_coords:
                sq = Square(
                    side_length=cell * 0.92,
                    stroke_width=0,
                    fill_color=COLORS["b"],
                    fill_opacity=0.18,
                ).move_to((rx, ry, 0.0))
                path_boxes.add(sq)

            if (r, c) == (13, 1):
                t_highlight.start_new_path(corners[0])
                for pt in (*corners[1:], corners[0]):
                    t_highlight.add_line_to(pt)

    bg_boxes.set_stroke(color=TRACK, width=0.8, opacity=0.65)
    bg_wires.set_stroke(color=MUTED, width=0.7, opacity=0.30)
    t_highlight.set_stroke(color=COLORS["y"], width=2.0, opacity=0.95)

    return VGroup(bg_boxes, bg_wires), path_boxes, t_highlight


def set_polyline(mob: VMobject, pts: list[np.ndarray[Any, Any]]) -> None:
    mob.clear_points()
    if len(pts) < 2:
        return
    mob.start_new_path(pts[0])
    for pt in pts[1:]:
        mob.add_line_to(pt)


class Day(Scene):
    def construct(self) -> None:
        rooms = parse(INPUT.read_text())
        n = len(rooms["T"][0])

        lvl0_mats: dict[str, Matrix] = {}
        lvl0_paths: dict[str, dict[tuple[int, int], list[Pos]]] = {}
        for name, (_, mun) in rooms.items():
            mat, paths = bfs_paths(mun)
            lvl0_mats[name] = mat
            lvl0_paths[name] = paths

        level_dists: list[int] = []
        lvl1_t_path: list[PathStep] = []
        cur_dists = lvl0_mats

        for lvl in range(1, 10):
            found, room_paths = solve_room(rooms["T"][0], cur_dists, 2)
            ans = found[3]
            assert ans is not None
            level_dists.append(ans)
            if lvl == 1:
                lvl1_t_path = room_paths[3]

            if lvl < 9:
                nxt_dists: dict[str, Matrix] = {}
                for name, (rec, _) in rooms.items():
                    nxt_dists[name] = [
                        solve_room(rec, cur_dists, p)[0] for p in range(4)
                    ]
                cur_dists = nxt_dists

        header, counter, caption = frame("Day 12", "Unfathomable Workshop")
        for mob in (header, counter, caption):
            mob.set_z_index(10)
        size = counter.font_size
        where = counter.get_center()
        avail_w = config.frame_width - 0.55

        top_mask = (
            Rectangle(width=config.frame_width + 0.5, height=3.0, stroke_width=0, fill_color="#000000", fill_opacity=1.0)
            .move_to((0.0, BAND_TOP + 1.5, 0.0))
            .set_z_index(8)
        )
        bot_mask = (
            Rectangle(width=config.frame_width + 0.5, height=3.0, stroke_width=0, fill_color="#000000", fill_opacity=1.0)
            .move_to((0.0, BAND_BOTTOM - 1.5, 0.0))
            .set_z_index(8)
        )
        self.add(top_mask, bot_mask)

        note = say("every 19×19 room has 4 doors").set_z_index(10)

        chime(self, 0, 0, 1, 26)
        self.play(
            FadeIn(header, shift=0.1 * UP),
            FadeIn(caption),
            FadeIn(counter),
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )

        h_mun = rooms["h"][1]
        h_side = min(avail_w - 0.4, 2.35)
        h_cell = h_side / n
        h_cy = MID_Y - 0.10
        h_walls = wall_mob(h_mun, 0.0, h_cy, h_cell)

        h_doors = door_coords(n)
        h_door_dots = VGroup(
            *(
                Dot(cell_pt(r, c, n, 0.0, h_cy, h_cell), radius=0.055, color=GREEN).set_z_index(4)
                for r, c in h_doors
            )
        )
        h_lbl = (
            mono('Room "h"  (19×19)', 13, MUTED)
            .next_to(h_walls, direction=UP, buff=0.12)
            .set_z_index(10)
        )

        chime(self, 1, 0, 1, 30)
        self.play(
            FadeIn(h_walls),
            FadeIn(h_door_dots),
            FadeIn(h_lbl),
            FadeIn(note),
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )

        h_pairs = [(i, j) for i in range(4) for j in range(i + 1, 4)]
        h_path_mobs: list[VMobject] = []
        h_path_pts: list[list[np.ndarray[Any, Any]]] = []
        pair_cols = (
            COLORS["b"],
            COLORS["y"],
            COLORS["r"],
            COLORS["v"],
            COLORS["o"],
            GREEN,
        )

        for k, pair in enumerate(h_pairs):
            pts = [
                cell_pt(r, c, n, 0.0, h_cy, h_cell) for r, c in lvl0_paths["h"][pair]
            ]
            mob = VMobject().set_stroke(color=pair_cols[k], width=2.4, opacity=0.88).set_z_index(3)
            h_path_mobs.append(mob)
            h_path_pts.append(pts)

        h_paths_group = VGroup(*h_path_mobs)

        def anim_h_paths(_mob: Mobject, alpha: float) -> None:
            for mob, pts in zip(h_path_mobs, h_path_pts):
                k = max(1, min(len(pts), round(alpha * len(pts))))
                set_polyline(mob, pts[:k])

        self.play(
            UpdateFromAlphaFunc(h_paths_group, anim_h_paths),
            run_time=1.6,
            rate_func=rf.ease_in_out_cubic,
        )
        chime(self, 1, 0, 1, 35)

        port_node = build_port_node(lvl0_mats["h"], 0.0, h_cy, 1.55, stroke_w=3.2)
        h_full = VGroup(h_walls, h_door_dots, h_paths_group)

        self.play(
            FadeTransform(h_full, port_node),
            FadeOut(h_lbl),
            Transform(note, say("reduce each room to 4 ports").set_z_index(10)),
            run_time=frames(18),
            rate_func=rf.ease_in_out_cubic,
        )
        self.wait(0.35)

        t_rec = rooms["T"][0]
        t_size = 2.40
        t_cy = MID_Y - 0.10
        t_bg, t_path_boxes, t_highlight = build_t_grid(
            t_rec, lvl0_mats, lvl1_t_path, 0.0, t_cy, t_size
        )

        t_cell = t_size / n
        micro_cell = t_cell / n
        fine_pts: list[np.ndarray[Any, Any]] = []

        for sr, sc, pin, pout in lvl1_t_path:
            sub_room = t_rec[sr][sc]
            sub_pts = lvl0_paths[sub_room][(pin, pout)]
            rx = (sc - (n - 1) / 2) * t_cell
            ry = t_cy - (sr - (n - 1) / 2) * t_cell
            for mr, mc in sub_pts:
                fine_pts.append(cell_pt(mr, mc, n, rx, ry, micro_cell))

        fine_line = VMobject().set_stroke(color=COLORS["b"], width=2.2).set_z_index(3)
        fine_dot = Dot(fine_pts[0], radius=0.05, color=GREEN).set_z_index(5)
        t_lbl = mono("exp 0 · 361×361", 13, MUTED).next_to(t_bg, direction=UP, buff=0.10).set_z_index(10)
        t_scene_group = VGroup(t_bg, t_path_boxes, fine_line, fine_dot)

        self.play(
            FadeOut(port_node),
            FadeIn(t_bg),
            FadeIn(t_lbl),
            FadeIn(fine_dot),
            Transform(note, say("shortest path across room T").set_z_index(10)),
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )

        def anim_t_fine(_mob: Mobject, alpha: float) -> None:
            k = max(1, min(len(fine_pts), round(alpha * len(fine_pts))))
            set_polyline(fine_line, fine_pts[:k])
            fine_dot.move_to(fine_pts[k - 1])

        def anim_t_boxes(_mob: Mobject, alpha: float) -> None:
            n_boxes = len(t_path_boxes)
            lit = round(alpha * n_boxes)
            for idx, box in enumerate(t_path_boxes):
                box.set_opacity(0.24 if idx < lit else 0.0)

        chime(self, 0, 0, 1, 24)
        self.play(
            UpdateFromAlphaFunc(t_scene_group, anim_t_fine),
            UpdateFromAlphaFunc(t_path_boxes, anim_t_boxes),
            counter_lerp(counter, 0, level_dists[0], size, where),
            run_time=3.0,
            rate_func=rf.ease_in_out_cubic,
        )
        chime(self, 1, 0, 1, 55)
        self.wait(0.45)

        rx13 = (1 - (n - 1) / 2) * t_cell
        ry13 = t_cy - (13 - (n - 1) / 2) * t_cell

        inner_bg, inner_boxes, _ = build_t_grid(
            t_rec, lvl0_mats, lvl1_t_path, rx13, ry13, t_cell
        )
        inner_line = VMobject().set_stroke(color=GREEN, width=1.6).set_z_index(4)
        inner_pts = [
            np.array(
                [
                    rx13 + (sc - (n - 1) / 2) * (t_cell / n),
                    ry13 - (sr - (n - 1) / 2) * (t_cell / n),
                    0.0,
                ]
            )
            for sr, sc, _, _ in lvl1_t_path
        ]
        set_polyline(inner_line, inner_pts)
        inner_group = VGroup(inner_bg, inner_boxes, inner_line)

        self.play(
            FadeIn(t_highlight),
            Transform(note, say("every T contains another T").set_z_index(10)),
            run_time=frames(10),
        )
        self.add(inner_group)

        zoom_anchor = np.array([rx13, ry13, 0.0])
        target_center = np.array([0.0, MID_Y, 0.0])
        zoom_pack = VGroup(t_bg, t_path_boxes, fine_line, fine_dot, t_highlight, inner_group)

        self.play(
            FadeOut(t_lbl),
            zoom_pack.animate.scale(6.2, about_point=zoom_anchor).shift(
                target_center - zoom_anchor
            ),
            counter_lerp(counter, level_dists[0], level_dists[1], size, where),
            run_time=1.8,
            rate_func=rf.ease_in_out_cubic,
        )
        chime(self, 1, 0, 1, 45)
        self.wait(0.35)

        row_top = 1.15
        row_bot = -1.25
        max_log = math.log10(level_dists[-1])
        tower_rows: list[VGroup] = []
        left_x = -avail_w / 2 + 0.08
        bar_x0 = left_x + 0.72
        bar_max_w = 1.75

        for lvl_idx, dist_val in enumerate(level_dists):
            ry = row_top + (row_bot - row_top) * (lvl_idx / 8)
            is_last = lvl_idx == 8
            col = GREEN if is_last else COLORS["b"]

            lbl = mono(f"exp {lvl_idx}", 11, GREEN if is_last else MUTED)
            lbl.move_to(np.array([left_x + 0.28, ry, 0.0]))

            bw = max(0.14, (math.log10(dist_val) / max_log) * bar_max_w)
            bar = RoundedRectangle(
                width=bw,
                height=0.16,
                corner_radius=0.04,
                stroke_width=0,
                fill_color=col,
                fill_opacity=0.90 if is_last else 0.75,
            ).move_to(np.array([bar_x0 + bw / 2, ry, 0.0]))

            val_txt = mono(f"{dist_val:,}", 10, INK if is_last else MUTED)
            val_txt.next_to(bar, direction=RIGHT, buff=0.10)
            if val_txt.get_right()[0] > avail_w / 2:
                val_txt.scale((avail_w / 2 - bar.get_right()[0] - 0.12) / val_txt.width)
                val_txt.next_to(bar, direction=RIGHT, buff=0.10)

            tower_rows.append(VGroup(lbl, bar, val_txt))

        self.play(
            FadeOut(zoom_pack),
            FadeIn(tower_rows[0]),
            FadeIn(tower_rows[1]),
            Transform(note, say("8 recursive expansions").set_z_index(10)),
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )

        for lvl_idx in range(2, 9):
            chime(self, lvl_idx, 0, 8, 22)
            prev_val = level_dists[lvl_idx - 1]
            cur_val = level_dists[lvl_idx]
            self.play(
                FadeIn(tower_rows[lvl_idx], shift=0.06 * UP),
                counter_lerp(counter, prev_val, cur_val, size, where),
                run_time=pace(lvl_idx - 2, 7, frames(11), frames(7)),
                rate_func=rf.ease_out_cubic,
            )

        chime(self, 8, 0, 8, 70)
        self.play(
            reading(counter, str(level_dists[-1]), size, where),
            Transform(note, say("322.7B × 322.7B workshop").set_z_index(10)),
            run_time=frames(16),
            rate_func=rf.ease_out_cubic,
        )
        self.wait(1.4)
