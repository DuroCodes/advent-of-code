from pathlib import Path

import numpy as np
from manim import (
    UP,
    Dot,
    FadeIn,
    FadeOut,
    Rectangle,
    Scene,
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
    CLAY,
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

INPUT = Path(__file__).resolve().parents[2] / "2026" / "input" / "day9.txt"

PIPES = (
    ("|", 0b0101, 2),
    ("-", 0b1010, 3),
    ("F", 0b0110, 5),
    ("7", 0b1100, 7),
    ("L", 0b0011, 11),
    ("J", 0b1001, 13),
)
DIRS = ((-1, 0, 0b0001), (0, 1, 0b0010), (1, 0, 0b0100), (0, -1, 0b1000))
OPP = {0b0001: 0b0100, 0b0010: 0b1000, 0b0100: 0b0001, 0b1000: 0b0010}
PIPE_BITS = [bits for _, bits, _ in PIPES]
PIPE_COST = [cost for _, _, cost in PIPES]
ALL_PIPES = (1 << len(PIPES)) - 1
MID_Y = (BAND_TOP + BAND_BOTTOM) / 2
WIN_SIZE = 36


def frames(n):
    return n / config.frame_rate


def parse(raw):
    lookup = {shape: 1 << i for i, (shape, _, _) in enumerate(PIPES)}

    return [
        [lookup[ch] if ch in lookup else (ALL_PIPES if ch == "." else 0) for ch in line]
        for line in raw.splitlines()
    ]


def open_bits(mask):
    res = 0

    for i, bits in enumerate(PIPE_BITS):
        if mask & (1 << i):
            res |= bits

    return res


def forced_bits(mask):
    if mask == 0:
        return 0

    res = 0b1111

    for i, bits in enumerate(PIPE_BITS):
        if mask & (1 << i):
            res &= bits

    return res


def forbid_dir(link, r, c, have, rows, cols, total):
    if have == 0:
        return 0

    dr, dc = next((dr, dc) for dr, dc, bit in DIRS if bit == have)
    rr, cc = r + dr, c + dc

    if not (0 <= rr < rows and 0 <= cc < cols):
        return 0

    pos = (rr, cc)
    frm = OPP[have]
    length = 2

    while pos != (r, c) and length < total:
        pr, pc = pos
        nxt = None

        for dr2, dc2, bit in DIRS:
            if (link[pr][pc] & bit) and bit != frm:
                nr, nc = pr + dr2, pc + dc2
                if 0 <= nr < rows and 0 <= nc < cols:
                    nxt = ((nr, nc), OPP[bit])
                break

        if nxt is None:
            break

        pos, frm = nxt
        length += 1

    if pos == (r, c) or length >= total:
        return 0

    for dr2, dc2, bit in DIRS:
        if bit != have and (r + dr2, c + dc2) == pos:
            return bit

    return 0


def propagate(masks, use_loop=False, total=0):
    rows, cols = len(masks), len(masks[0])
    link = [[forced_bits(m) for m in row] for row in masks] if use_loop else None
    nxt = [row[:] for row in masks]

    for r in range(rows):
        for c in range(cols):
            mask = masks[r][c]

            if mask.bit_count() <= 1:
                continue

            need = 0
            allow = 0

            for dr, dc, bit in DIRS:
                rr, cc = r + dr, c + dc
                near = masks[rr][cc] if 0 <= rr < rows and 0 <= cc < cols else 0
                back = OPP[bit]

                if forced_bits(near) & back:
                    need |= bit

                if open_bits(near) & back:
                    allow |= bit

            if link is not None:
                allow &= ~forbid_dir(link, r, c, forced_bits(mask), rows, cols, total)

            kept = 0

            for i, bits in enumerate(PIPE_BITS):
                if (mask & (1 << i)) and (bits & need) == need and (bits & allow) == bits:
                    kept |= 1 << i

            nxt[r][c] = kept

    return nxt


def solved_cells(masks):
    return {
        (r, c): forced_bits(mask)
        for r, row in enumerate(masks)
        for c, mask in enumerate(row)
        if mask.bit_count() == 1
    }


def solve_waves(board):
    total = sum(1 for row in board for mask in row if mask != 0)
    given = solved_cells(board)
    cur = board
    known = set(given)

    p1_waves = []

    while True:
        nxt = propagate(cur)
        if nxt == cur:
            break

        now = solved_cells(nxt)
        fresh = {pos: now[pos] for pos in now if pos not in known}

        if fresh:
            p1_waves.append(fresh)
            known.update(fresh)

        cur = nxt

    p1_masks = cur
    undecided = [
        (r, c) for r, row in enumerate(cur) for c, mask in enumerate(row) if mask.bit_count() > 1
    ]

    p2_waves = []

    while True:
        nxt = propagate(cur, use_loop=True, total=total)
        if nxt == cur:
            break

        now = solved_cells(nxt)
        fresh = {pos: now[pos] for pos in now if pos not in known}

        if fresh:
            p2_waves.append(fresh)
            known.update(fresh)

        cur = nxt

    return given, p1_waves, undecided, p2_waves, p1_masks, cur, total


def total_cost(masks):
    total = 0

    for r, row in enumerate(masks):
        for c, mask in enumerate(row):
            if mask.bit_count() == 1:
                idx = mask.bit_length() - 1
                total += PIPE_COST[idx] * (1 + r + 1000 * c)

    return total


def trace_loop(masks):
    rows, cols = len(masks), len(masks[0])
    start = next((r, c) for r in range(rows) for c in range(cols) if masks[r][c] != 0)
    pos = start
    frm = 0
    order = []

    while True:
        order.append(pos)
        r, c = pos
        bits = forced_bits(masks[r][c])

        for dr, dc, bit in DIRS:
            if (bits & bit) and bit != frm:
                pos = (r + dr, c + dc)
                frm = OPP[bit]
                break

        if pos == start:
            break

    return order


def best_window(board, undecided, size):
    rows, cols = len(board), len(board[0])
    if rows <= size and cols <= size:
        return 0, 0, rows, cols

    stuck = set(undecided)
    best = None

    for r0 in range(0, rows - size + 1, 2):
        for c0 in range(0, cols - size + 1, 2):
            u = sum(
                1 for r in range(r0, r0 + size) for c in range(c0, c0 + size) if (r, c) in stuck
            )
            rocks = sum(
                1 for r in range(r0, r0 + size) for c in range(c0, c0 + size) if board[r][c] == 0
            )
            score = u + min(rocks, 60) * 3

            if best is None or score > best[0]:
                best = (score, r0, c0)

    assert best is not None
    return best[1], best[2], size, size


def crop_waves(waves, r0, c0, h, w):
    groups: list[tuple[dict[tuple[int, int], int], int]] = []
    pending = {}
    global_count = 0

    for wave in waves:
        global_count += len(wave)
        inside = {
            pos: bits
            for pos, bits in wave.items()
            if r0 <= pos[0] < r0 + h and c0 <= pos[1] < c0 + w
        }

        if not inside:
            continue

        if len(inside) <= 2 and groups:
            pending.update(inside)
            continue

        groups.append((inside, global_count))

    if pending:
        groups.append((pending, global_count))

    return groups


def cell_center(r, c, r0, c0, h, w, cell):
    ox = -(w - 1) * cell / 2
    oy = MID_Y + (h - 1) * cell / 2

    return np.array([ox + (c - c0) * cell, oy - (r - r0) * cell, 0.0])


def pipe_batch(cells, r0, c0, h, w, cell, color, stroke_width, z_index):
    mob = VMobject()
    half = cell / 2

    for (r, c), bits in cells.items():
        if not (r0 <= r < r0 + h and c0 <= c < c0 + w):
            continue

        center = cell_center(r, c, r0, c0, h, w, cell)
        arms = [
            center + np.array([dc * half, -dr * half, 0.0]) for dr, dc, bit in DIRS if bits & bit
        ]

        if len(arms) == 2:
            mob.start_new_path(arms[0])
            mob.add_line_to(center)
            mob.add_line_to(arms[1])

    mob.set_stroke(color=color, width=stroke_width, opacity=1)
    mob.set_z_index(z_index)

    return mob


def rock_dots(board, r0, c0, h, w, cell, stroke_width):
    mob = VMobject()
    arm = cell * 0.25

    for r in range(r0, r0 + h):
        for c in range(c0, c0 + w):
            if board[r][c] != 0:
                continue

            center = cell_center(r, c, r0, c0, h, w, cell)
            mob.start_new_path(center + np.array([-arm, -arm, 0.0]))
            mob.add_line_to(center + np.array([arm, arm, 0.0]))
            mob.start_new_path(center + np.array([-arm, arm, 0.0]))
            mob.add_line_to(center + np.array([arm, -arm, 0.0]))

    mob.set_stroke(color=TRACK, width=stroke_width, opacity=0.95)
    mob.set_z_index(1)

    return mob


def open_marks(spots, r0, c0, h, w, cell, stroke_width):
    mob = VMobject()
    arm = cell * 0.24

    for r, c in spots:
        if not (r0 <= r < r0 + h and c0 <= c < c0 + w):
            continue

        center = cell_center(r, c, r0, c0, h, w, cell)
        mob.start_new_path(center + np.array([-arm, 0.0, 0.0]))
        mob.add_line_to(center + np.array([arm, 0.0, 0.0]))
        mob.start_new_path(center + np.array([0.0, -arm, 0.0]))
        mob.add_line_to(center + np.array([0.0, arm, 0.0]))

    mob.set_stroke(color=COLORS["o"], width=stroke_width, opacity=0.95)
    mob.set_z_index(3)

    return mob


def best_follow_start(order, r0, c0, h, w, length):
    n = len(order)
    best = None

    for i, (r, c) in enumerate(order):
        if not (r0 + 8 <= r < r0 + h - 8 and c0 + 8 <= c < c0 + w - 8):
            continue

        seg = [order[(i + k) % n] for k in range(length)]
        rs = [p[0] for p in seg]
        cs = [p[1] for p in seg]
        margin = min(min(rs), 139 - max(rs), min(cs), 139 - max(cs))

        if margin < 10:
            continue

        span = (max(rs) - min(rs)) + (max(cs) - min(cs))
        score = span + margin

        if best is None or score > best[0]:
            best = (score, i)

    return 0 if best is None else best[1]


def tip_at(walk, k_float):
    n = len(walk)
    k_head = min(int(k_float), n - 1)
    frac = max(0.0, min(1.0, k_float - k_head))

    if k_head < n - 1 and frac > 0.0:
        r1, c1 = walk[k_head]
        r2, c2 = walk[k_head + 1]
        return r1 + (r2 - r1) * frac, c1 + (c2 - c1) * frac

    return float(walk[k_head][0]), float(walk[k_head][1])


def clamp_view(vr, vc, view, rows, cols):
    lo_r = view / 2 - 0.5
    hi_r = rows - view / 2 - 0.5
    lo_c = view / 2 - 0.5
    hi_c = cols - view / 2 - 0.5

    vr = (rows - 1) / 2 if lo_r >= hi_r else min(max(vr, lo_r), hi_r)
    vc = (cols - 1) / 2 if lo_c >= hi_c else min(max(vc, lo_c), hi_c)

    return vr, vc


def add_clipped_hv(mob, r1, c1, r2, c2, r_min, r_max, c_min, c_max, vr, vc, cell):
    if r1 == r2:
        if not (r_min <= r1 <= r_max):
            return
        a, b = max(c_min, min(c1, c2)), min(c_max, max(c1, c2))
        if b <= a:
            return
        p1 = np.array([(a - vc) * cell, MID_Y - (r1 - vr) * cell, 0.0])
        p2 = np.array([(b - vc) * cell, MID_Y - (r1 - vr) * cell, 0.0])
    else:
        if not (c_min <= c1 <= c_max):
            return
        a, b = max(r_min, min(r1, r2)), min(r_max, max(r1, r2))
        if b <= a:
            return
        p1 = np.array([(c1 - vc) * cell, MID_Y - (a - vr) * cell, 0.0])
        p2 = np.array([(c1 - vc) * cell, MID_Y - (b - vr) * cell, 0.0])

    mob.start_new_path(p1)
    mob.add_line_to(p2)


def fill_viewport(
    rocks_mob,
    pipes_mob,
    trace_mob,
    tip_dot,
    bits_grid,
    walk,
    step_idx,
    vr,
    vc,
    view,
    k_float,
    side,
    tip_opacity=1.0,
):
    rows, cols = len(bits_grid), len(bits_grid[0])
    cell = side / view
    r_min, r_max = vr - view / 2, vr + view / 2
    c_min, c_max = vc - view / 2, vc + view / 2
    r_lo, r_hi = max(0, int(r_min)), min(rows, int(r_max) + 2)
    c_lo, c_hi = max(0, int(c_min)), min(cols, int(c_max) + 2)

    n = len(walk)
    k_head = min(int(k_float), n - 1)
    frac = max(0.0, min(1.0, k_float - k_head))

    rocks_mob.clear_points()
    pipes_mob.clear_points()
    trace_mob.clear_points()

    for r in range(r_lo, r_hi):
        row_bits = bits_grid[r]
        row_idx = step_idx[r]

        for c in range(c_lo, c_hi):
            bits = row_bits[c]

            if bits == 0:
                if r_min + 0.25 <= r <= r_max - 0.25 and c_min + 0.25 <= c <= c_max - 0.25:
                    cx = (c - vc) * cell
                    cy = MID_Y - (r - vr) * cell
                    arm = 0.25 * cell
                    rocks_mob.start_new_path(np.array([cx - arm, cy - arm, 0.0]))
                    rocks_mob.add_line_to(np.array([cx + arm, cy + arm, 0.0]))
                    rocks_mob.start_new_path(np.array([cx - arm, cy + arm, 0.0]))
                    rocks_mob.add_line_to(np.array([cx + arm, cy - arm, 0.0]))
                continue

            for dr, dc, bit in DIRS:
                if bits & bit:
                    add_clipped_hv(
                        pipes_mob,
                        r,
                        c,
                        r + dr * 0.5,
                        c + dc * 0.5,
                        r_min,
                        r_max,
                        c_min,
                        c_max,
                        vr,
                        vc,
                        cell,
                    )

            idx = row_idx[c]
            if 0 <= idx < k_head:
                nr, nc = walk[idx + 1]
                add_clipped_hv(trace_mob, r, c, nr, nc, r_min, r_max, c_min, c_max, vr, vc, cell)
            elif idx == n - 1 and k_float >= n - 0.01:
                nr, nc = walk[0]
                add_clipped_hv(trace_mob, r, c, nr, nc, r_min, r_max, c_min, c_max, vr, vc, cell)

    if k_head < n - 1 and frac > 0.0:
        r1, c1 = walk[k_head]
        r2, c2 = walk[k_head + 1]
        tr = r1 + (r2 - r1) * frac
        tc = c1 + (c2 - c1) * frac
        add_clipped_hv(trace_mob, r1, c1, tr, tc, r_min, r_max, c_min, c_max, vr, vc, cell)
    else:
        tr, tc = walk[k_head]

    pipe_w = max(0.95, min(3.4, 2.4 * 36 / view))
    rock_w = max(1.05, min(3.2, 2.6 * 36 / view))
    trace_w = max(1.3, min(4.2, 3.0 * 36 / view))

    rocks_mob.set_stroke(color=TRACK, width=rock_w, opacity=0.95)
    pipes_mob.set_stroke(color=INK, width=pipe_w, opacity=1.0)
    trace_mob.set_stroke(color=GREEN, width=trace_w, opacity=1.0)

    tip_pos = np.array([(tc - vc) * cell, MID_Y - (tr - vr) * cell, 0.0])
    tip_r = max(0.018, cell * 0.34)
    tip_dot.become(Dot(tip_pos, radius=tip_r, color=COLORS["y"], fill_opacity=tip_opacity))
    tip_dot.set_z_index(6)


def snap(counter, body, size, where):
    shown = text(body, size, weight="MEDIUM")
    fit(shown, config.frame_width - 0.55)
    shown.move_to(where)
    counter.become(shown)


def reading(counter, body, size, where):
    shown = text(body, size, weight="MEDIUM")
    fit(shown, config.frame_width - 0.55)
    shown.move_to(where)

    return Transform(counter, shown)


def say(body):
    shown = text(body, 18, MUTED)
    fit(shown, config.frame_width - 0.6)
    shown.move_to((0.0, NOTE_Y, 0.0))

    return shown


class Day(Scene):
    def construct(self):
        board = parse(INPUT.read_text())
        rows, cols = len(board), len(board[0])
        side = min(config.frame_width - 0.6, BAND_TOP - BAND_BOTTOM - 0.16)

        given, p1_waves, undecided, p2_waves, p1_masks, p2_masks, total = solve_waves(board)
        p1_answer = total_cost(p1_masks)
        p2_answer = total_cost(p2_masks)
        order = trace_loop(p2_masks)

        r0, c0, wh, ww = best_window(board, undecided, WIN_SIZE)
        z_cell = side / max(wh, ww)

        header, counter, caption = frame("Day 9", "Peaceful Parlor")
        size = counter.font_size
        where = counter.get_center()
        note = say("intact traces")

        border = Rectangle(
            width=ww * z_cell + 0.08,
            height=wh * z_cell + 0.08,
            stroke_color=TRACK,
            stroke_width=1.6,
            fill_opacity=0,
        ).move_to((0.0, MID_Y, 0.0))

        rocks = rock_dots(board, r0, c0, wh, ww, z_cell, 2.6)
        seeds = pipe_batch(given, r0, c0, wh, ww, z_cell, CLAY, 2.5, 2)

        chime(self, 0, 0, 1, 28)
        self.play(
            FadeIn(header, shift=0.1 * UP),
            FadeIn(caption),
            FadeIn(counter),
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )
        chime(self, 1, 0, 1, 36)
        self.play(
            FadeIn(border),
            FadeIn(rocks),
            FadeIn(seeds),
            FadeIn(note),
            reading(counter, f"{len(given)} / {total}", size, where),
            run_time=frames(18),
            rate_func=rf.ease_out_cubic,
        )
        self.wait(0.45)

        p1_groups = crop_waves(p1_waves, r0, c0, wh, ww)
        drawn_p1 = []

        self.play(Transform(note, say("deducing traces")), run_time=frames(8))

        for i, (wave, delta) in enumerate(p1_groups):
            solved = len(given) + delta
            batch = pipe_batch(wave, r0, c0, wh, ww, z_cell, COLORS["b"], 2.9, 2)
            drawn_p1.append(batch)
            snap(counter, f"{solved} / {total}", size, where)
            anims = [FadeIn(batch)]

            if i > 0:
                anims.append(drawn_p1[i - 1].animate.set_stroke(color=INK, width=2.4))

            chime(self, i, 0, len(p1_groups) - 1, 16)
            self.play(
                *anims,
                run_time=pace(i, len(p1_groups), frames(12), frames(6)),
                rate_func=rf.ease_out_cubic,
            )

        p1_total = total - len(undecided)
        amber = open_marks(undecided, r0, c0, wh, ww, z_cell, 2.6)
        snap(counter, f"{p1_total} / {total}", size, where)
        chime(self, 0, 0, 1, 22)
        self.play(
            drawn_p1[-1].animate.set_stroke(color=INK, width=2.4),
            FadeIn(amber),
            Transform(note, say(f"{len(undecided)} damaged left")),
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )
        self.wait(0.65)
        chime(self, 1, 0, 1, 70)
        self.play(
            Transform(note, say("partial print time")),
            reading(counter, str(p1_answer), size, where),
            run_time=frames(16),
            rate_func=rf.ease_out_cubic,
        )
        self.wait(1.0)

        nxt = text("part 2", caption.font_size, MUTED).move_to(caption)
        p2_groups = crop_waves(p2_waves, r0, c0, wh, ww)
        drawn_p2 = []
        remaining = set(undecided)

        self.play(
            Transform(caption, nxt),
            Transform(note, say("forbidding short loops")),
            reading(counter, f"{p1_total} / {total}", size, where),
            run_time=frames(12),
            rate_func=rf.ease_out_cubic,
        )

        for i, (wave, delta) in enumerate(p2_groups):
            solved = p1_total + delta
            remaining.difference_update(wave.keys())
            batch = pipe_batch(wave, r0, c0, wh, ww, z_cell, COLORS["g"], 3.0, 4)
            drawn_p2.append(batch)
            self.remove(amber)
            amber = (
                open_marks(sorted(remaining), r0, c0, wh, ww, z_cell, 2.6)
                if remaining
                else VMobject()
            )
            self.add(amber)
            snap(counter, f"{solved} / {total}", size, where)
            anims = [FadeIn(batch)]

            if i > 0:
                anims.append(drawn_p2[i - 1].animate.set_stroke(color=INK, width=2.4))

            chime(self, i, 0, len(p2_groups) - 1, 18)
            self.play(
                *anims,
                run_time=pace(i, len(p2_groups), frames(12), frames(6)),
                rate_func=rf.ease_out_cubic,
            )

        follow_len = 120
        start_idx = best_follow_start(order, r0, c0, wh, ww, follow_len)
        walk = order[start_idx:] + order[:start_idx]
        bits_grid = [[forced_bits(m) for m in row] for row in p2_masks]
        step_idx = [[-1] * cols for _ in range(rows)]

        for idx, (r, c) in enumerate(walk):
            step_idx[r][c] = idx

        self.play(
            FadeOut(amber),
            drawn_p2[-1].animate.set_stroke(color=INK, width=2.4),
            Transform(note, say("one closed circuit")),
            reading(counter, f"{total} / {total}", size, where),
            run_time=frames(10),
            rate_func=rf.ease_out_cubic,
        )

        dyn_rocks = VMobject().set_z_index(1)
        dyn_pipes = VMobject().set_z_index(2)
        dyn_trace = VMobject().set_z_index(4)
        tip_dot = Dot(radius=0.04, color=COLORS["y"]).set_z_index(6)
        viewport = VGroup(dyn_rocks, dyn_pipes, dyn_trace, tip_dot)

        start_vr, start_vc = r0 + (wh - 1) / 2, c0 + (ww - 1) / 2
        lock_vr, lock_vc = float(walk[0][0]), float(walk[0][1])
        zoom_view = 20.0
        fill_viewport(
            dyn_rocks,
            dyn_pipes,
            dyn_trace,
            tip_dot,
            bits_grid,
            walk,
            step_idx,
            start_vr,
            start_vc,
            float(wh),
            0.0,
            side,
            tip_opacity=0.0,
        )
        self.remove(rocks, seeds, *drawn_p1, *drawn_p2)
        self.add(viewport)

        def lock_update(_mob, alpha):
            e = rf.ease_in_out_cubic(alpha)
            vr = start_vr + (lock_vr - start_vr) * e
            vc = start_vc + (lock_vc - start_vc) * e
            view = wh + (zoom_view - wh) * e
            fill_viewport(
                dyn_rocks,
                dyn_pipes,
                dyn_trace,
                tip_dot,
                bits_grid,
                walk,
                step_idx,
                vr,
                vc,
                view,
                0.0,
                side,
                tip_opacity=e,
            )

        def follow_update(_mob, alpha):
            k = alpha * follow_len
            tr, tc = tip_at(walk, k)
            fill_viewport(
                dyn_rocks,
                dyn_pipes,
                dyn_trace,
                tip_dot,
                bits_grid,
                walk,
                step_idx,
                tr,
                tc,
                zoom_view,
                k,
                side,
                tip_opacity=1.0,
            )

        end_r, end_c = tip_at(walk, follow_len)
        full_vr, full_vc = (rows - 1) / 2, (cols - 1) / 2

        def zoom_out_update(_mob, alpha):
            e = rf.ease_in_out_cubic(alpha)
            view = zoom_view + (max(rows, cols) - zoom_view) * e
            vr = end_r + (full_vr - end_r) * e
            vc = end_c + (full_vc - end_c) * e
            vr, vc = clamp_view(vr, vc, view, rows, cols)
            k = follow_len + (len(walk) - follow_len) * rf.ease_in_cubic(alpha)
            tip_alpha = max(0.0, 1.0 - alpha * 1.4)
            fill_viewport(
                dyn_rocks,
                dyn_pipes,
                dyn_trace,
                tip_dot,
                bits_grid,
                walk,
                step_idx,
                vr,
                vc,
                view,
                k,
                side,
                tip_opacity=tip_alpha,
            )

        self.play(
            UpdateFromAlphaFunc(viewport, lock_update),
            run_time=frames(18),
            rate_func=rf.linear,
        )
        self.play(
            UpdateFromAlphaFunc(viewport, follow_update),
            run_time=5.0,
            rate_func=rf.linear,
        )
        self.play(
            UpdateFromAlphaFunc(viewport, zoom_out_update),
            run_time=2.4,
            rate_func=rf.linear,
        )
        chime(self, 1, 0, 1, 70)
        self.play(
            reading(counter, str(p2_answer), size, where),
            Transform(note, say("total print time")),
            run_time=frames(16),
            rate_func=rf.ease_out_cubic,
        )
        self.wait(1.4)
