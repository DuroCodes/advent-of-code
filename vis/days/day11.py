from dataclasses import dataclass
import math
from pathlib import Path
from typing import Any

import numpy as np
from manim import (
    LEFT,
    RIGHT,
    UP,
    Dot,
    FadeIn,
    FadeOut,
    Line,
    Mobject,
    Rectangle,
    RoundedRectangle,
    Scene,
    Text,
    Transform,
    UpdateFromAlphaFunc,
    VGroup,
    VMobject,
    config,
)
from manim import rate_functions as rf

from theme import (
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

Interval = tuple[int, int]
INPUT = Path(__file__).resolve().parents[2] / "2026" / "input" / "day11.txt"


@dataclass(frozen=True)
class Insn:
    raw: str
    op: str
    x: int
    cond: str | None
    y: int | None


@dataclass
class BackStep:
    line_no: int
    insn: Insn
    intervals: list[Interval]
    count: int
    gaps: list[tuple[int, int]]


def frames(n: int) -> float:
    return n / config.frame_rate


def parse(raw: str) -> list[Insn]:
    insns: list[Insn] = []
    for line in raw.strip().splitlines():
        s = line.strip()
        if " if " in s:
            expr, cond_s = s.split(" if ")
            ck = "<" if " < " in cond_s else ">"
            y = int(cond_s.split(f" {ck} ")[1])
            cond: str | None = ck
        else:
            expr, cond, y = s, None, None

        rhs = expr.removeprefix("acc = ")
        if rhs.startswith("acc + "):
            op, x = "+", int(rhs.removeprefix("acc + "))
        else:
            op, x = "-", int(rhs.removesuffix(" - acc"))

        insns.append(Insn(raw=s, op=op, x=x, cond=cond, y=y))
    return insns


def run_forward(insns: list[Insn], start: int) -> list[tuple[int, bool]]:
    acc = start
    trace: list[tuple[int, bool]] = [(acc, True)]

    for insn in insns:
        if insn.cond is None or insn.y is None:
            ok = True
        elif insn.cond == "<":
            ok = acc < insn.y
        else:
            ok = acc > insn.y

        if ok:
            acc = acc + insn.x if insn.op == "+" else insn.x - acc

        trace.append((acc, ok))

    return trace


def merge_intervals(items: list[Interval]) -> list[Interval]:
    valid = sorted((a, b) for a, b in items if a <= b)
    out: list[Interval] = []

    for a, b in valid:
        if out and a <= out[-1][1] + 1:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))

    return out


def invert_step(intervals: list[Interval], insn: Insn) -> list[Interval]:
    nxt: list[Interval] = []
    for a, b in intervals:
        pa, pb = (a - insn.x, b - insn.x) if insn.op == "+" else (insn.x - b, insn.x - a)
        if insn.cond is None or insn.y is None:
            nxt.append((pa, pb))
        elif insn.cond == "<":
            nxt.append((max(a, insn.y), b))
            nxt.append((pa, min(pb, insn.y - 1)))
        else:
            nxt.append((a, min(b, insn.y)))
            nxt.append((max(pa, insn.y + 1), pb))

    return merge_intervals(nxt)


def top_gaps(intervals: list[Interval], limit: int = 48) -> list[tuple[int, int]]:
    if len(intervals) <= 1:
        return []

    gaps = [
        (intervals[i + 1][0] - intervals[i][1] - 1, intervals[i][1] + 1, intervals[i + 1][0] - 1)
        for i in range(len(intervals) - 1)
    ]
    gaps.sort(reverse=True)
    return [(ga, gb) for _, ga, gb in gaps[:limit]]


def run_backward(insns: list[Insn], target: int) -> list[BackStep]:
    cur: list[Interval] = [(target, target)]
    steps: list[BackStep] = []

    for idx in range(len(insns) - 1, -1, -1):
        insn = insns[idx]
        cur = invert_step(cur, insn)
        cnt = sum(b - a + 1 for a, b in cur)
        steps.append(
            BackStep(
                line_no=idx + 1,
                insn=insn,
                intervals=cur,
                count=cnt,
                gaps=top_gaps(cur),
            )
        )

    return steps


def signed_log(val: int) -> float:
    if val == 0:
        return 0.0
    return math.copysign(math.log10(1.0 + abs(val)), val)


def fmt_si(val: int) -> str:
    sign = "-" if val < 0 else ""
    av = abs(val)
    for div, suf in ((10**12, "T"), (10**9, "B"), (10**6, "M"), (10**3, "K")):
        if av >= div:
            return f"{sign}{av / div:.1f}{suf}"
    return str(val)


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


def say(body: str) -> Text:
    shown = text(body, 18, MUTED)
    fit(shown, config.frame_width - 0.6)
    shown.move_to((0.0, NOTE_Y, 0.0))

    return shown


def insn_card(line_no: int, total: int, insn: Insn, ok: bool, y: float) -> VGroup:
    box = RoundedRectangle(
        width=config.frame_width - 0.55,
        height=0.58,
        corner_radius=0.10,
        stroke_color=TRACK,
        stroke_width=1.6,
        fill_color=TRACK,
        fill_opacity=0.18,
    ).move_to((0.0, y, 0.0))

    tag = mono(f"{line_no:>3}/{total}", 11, MUTED)
    tag.move_to(box.get_top() + np.array([0.0, 0.14, 0.0]))

    if not ok:
        col = MUTED
    elif insn.op == "-":
        col = COLORS["y"]
    else:
        col = COLORS["b"]

    code = mono(insn.raw, 13, col)
    fit(code, box.width - 0.28)
    code.move_to(box)

    return VGroup(box, tag, code)


def set_polyline(mob: VMobject, pts: list[np.ndarray[Any, Any]]) -> None:
    mob.clear_points()
    if len(pts) < 2:
        return
    mob.start_new_path(pts[0])
    for pt in pts[1:]:
        mob.add_line_to(pt)


def build_barcode(
    step: BackStep,
    width: float,
    height: float,
    y: float,
    bar_color: str,
) -> VGroup:
    lo, hi = step.intervals[0][0], step.intervals[-1][1]
    span = max(1, hi - lo)
    left_x = -width / 2

    base = Rectangle(
        width=width,
        height=height,
        stroke_color=TRACK,
        stroke_width=1.4,
        fill_color=bar_color,
        fill_opacity=0.88,
    ).move_to((0.0, y, 0.0))

    notches = VMobject()
    for ga, gb in step.gaps:
        xc = left_x + (((ga + gb) / 2 - lo) / span) * width
        gw = max(0.004, ((gb - ga + 1) / span) * width)
        x0 = max(left_x + 0.004, xc - gw / 2)
        x1 = min(left_x + width - 0.004, xc + gw / 2)
        xm = (x0 + x1) / 2
        notches.start_new_path(np.array([xm, y - height / 2, 0.0]))
        notches.add_line_to(np.array([xm, y + height / 2, 0.0]))

    notches.set_stroke(color="#000000", width=1.6, opacity=1.0)

    lbl_lo = (
        mono(fmt_si(lo), 11, MUTED)
        .next_to(base, direction=LEFT, buff=0.0)
        .shift(np.array([0.0, -height / 2 - 0.16, 0.0]))
    )
    lbl_lo.align_to(base, LEFT)

    lbl_hi = (
        mono(fmt_si(hi), 11, MUTED)
        .next_to(base, direction=RIGHT, buff=0.0)
        .shift(np.array([0.0, -height / 2 - 0.16, 0.0]))
    )
    lbl_hi.align_to(base, RIGHT)

    n_iv = len(step.intervals)
    unit = "interval" if n_iv == 1 else "intervals"
    cnt_lbl = text(f"{n_iv:,} {unit}", 14, bar_color, weight="MEDIUM")
    cnt_lbl.next_to(base, direction=UP, buff=0.08)

    return VGroup(base, notches, lbl_lo, lbl_hi, cnt_lbl)


class Day(Scene):
    def construct(self) -> None:
        insns = parse(INPUT.read_text())
        fwd = run_forward(insns, 2026)
        p1_answer = fwd[-1][0]

        back = run_backward(insns, 2026)
        p2_answer = back[-1].count

        header, counter, caption = frame("Day 11", "Sprawling Warehouse")
        size = counter.font_size
        where = counter.get_center()
        avail_w = config.frame_width - 0.55

        note = say("run 169 lines from 2026")

        chime(self, 0, 0, 1, 26)
        self.play(
            FadeIn(header, shift=0.1 * UP),
            FadeIn(caption),
            FadeIn(counter),
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )

        plot_x0 = -avail_w / 2 + 0.68
        plot_w = avail_w - 0.72
        plot_y0 = -0.35
        plot_h = 1.62
        max_log = max(abs(signed_log(v)) for v, _ in fwd)

        def fwd_pt(i: int, val: int) -> np.ndarray[Any, Any]:
            x = plot_x0 + (i / (len(fwd) - 1)) * plot_w
            y = plot_y0 + (signed_log(val) / max_log) * (plot_h / 2)
            return np.array([x, y, 0.0])

        fwd_pts = [fwd_pt(i, v) for i, (v, _) in enumerate(fwd)]

        axes = VGroup()
        zero_line = Line(
            np.array([plot_x0, plot_y0, 0.0]),
            np.array([plot_x0 + plot_w, plot_y0, 0.0]),
            stroke_color=TRACK,
            stroke_width=1.4,
        )
        axes.add(zero_line)

        for exp, lbl in ((12, "10^12"), (6, "10^6"), (-12, "-10^12"), (-6, "-10^6")):
            yy = plot_y0 + (exp / max_log) * (plot_h / 2)
            guide = Line(
                np.array([plot_x0, yy, 0.0]),
                np.array([plot_x0 + plot_w, yy, 0.0]),
                stroke_color=TRACK,
                stroke_width=0.9,
                stroke_opacity=0.45,
            )
            tag = mono(lbl, 9, MUTED).next_to(guide, direction=LEFT, buff=0.08)
            axes.add(guide, tag)

        shift_curve = VMobject().set_stroke(color=COLORS["b"], width=2.2)
        flip_curve = VMobject().set_stroke(color=COLORS["y"], width=2.2)
        tip_dot = Dot(fwd_pts[0], radius=0.055, color=GREEN).set_z_index(4)
        card = insn_card(1, len(insns), insns[0], fwd[1][1], 0.96)
        plot_group = VGroup(axes, shift_curve, flip_curve, tip_dot)

        chime(self, 1, 0, 1, 30)
        self.play(
            FadeIn(axes),
            FadeIn(card),
            FadeIn(tip_dot),
            FadeIn(note),
            reading(counter, "2026", size, where),
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )

        def anim_p1(_mob: Mobject, alpha: float) -> None:
            k = min(len(insns), max(1, round(alpha * len(insns))))
            shift_curve.clear_points()
            flip_curve.clear_points()

            for i in range(1, k + 1):
                p0, p1 = fwd_pts[i - 1], fwd_pts[i]
                _, ok = fwd[i]
                if not ok:
                    continue
                target = flip_curve if insns[i - 1].op == "-" else shift_curve
                target.start_new_path(p0)
                target.add_line_to(p1)

            tip_dot.move_to(fwd_pts[k])

        def anim_p1_card(mob: Mobject, alpha: float) -> None:
            k = min(len(insns), max(1, round(alpha * len(insns))))
            _, ok = fwd[k]
            mob.become(insn_card(k, len(insns), insns[k - 1], ok, 0.96))

        def anim_p1_counter(mob: Mobject, alpha: float) -> None:
            k = min(len(insns), round(alpha * len(insns)))
            snap(mob, str(fwd[k][0]), size, where)

        self.play(
            UpdateFromAlphaFunc(plot_group, anim_p1),
            UpdateFromAlphaFunc(card, anim_p1_card),
            UpdateFromAlphaFunc(counter, anim_p1_counter),
            run_time=5.4,
            rate_func=rf.ease_in_out_cubic,
        )
        chime(self, 1, 0, 1, 70)
        self.play(
            reading(counter, str(p1_answer), size, where),
            Transform(note, say("final accumulator")),
            run_time=frames(14),
            rate_func=rf.ease_out_cubic,
        )
        self.wait(0.85)

        nxt_cap = text("part 2", caption.font_size, MUTED).move_to(caption)
        rev_card = insn_card(169, len(insns), insns[-1], True, 1.06)

        gx0 = -avail_w / 2 + 0.62
        gw = avail_w - 0.66
        gy0 = -0.30
        gh = 0.84
        max_p2_log = math.log10(p2_answer)

        def b_pt(step_idx: int, cnt: int) -> np.ndarray[Any, Any]:
            x = gx0 + (step_idx / (len(back) - 1)) * gw
            y = gy0 + (math.log10(max(1, cnt)) / max_p2_log) * gh
            return np.array([x, y, 0.0])

        b_pts = [b_pt(i, s.count) for i, s in enumerate(back)]

        g_axes = VGroup()
        for exp, lbl in ((0, "1"), (7, "10^7"), (14, "10^14")):
            yy = gy0 + (exp / max_p2_log) * gh
            g_line = Line(
                np.array([gx0, yy, 0.0]),
                np.array([gx0 + gw, yy, 0.0]),
                stroke_color=TRACK,
                stroke_width=1.0,
                stroke_opacity=0.55,
            )
            g_axes.add(g_line, mono(lbl, 9, MUTED).next_to(g_line, direction=LEFT, buff=0.08))

        grow_solid = VMobject().set_stroke(color=COLORS["b"], width=2.6)
        grow_split = VMobject().set_stroke(color=GREEN, width=2.6)
        grow_dot = Dot(b_pts[0], radius=0.055, color=GREEN).set_z_index(4)
        growth_group = VGroup(g_axes, grow_solid, grow_split, grow_dot)

        barcode = build_barcode(back[0], avail_w - 0.35, 0.30, -0.96, COLORS["b"])

        self.play(
            FadeOut(plot_group),
            FadeOut(card),
            Transform(caption, nxt_cap),
            FadeIn(rev_card),
            FadeIn(growth_group),
            FadeIn(barcode),
            Transform(note, say("invert all 169 lines backwards")),
            reading(counter, "1", size, where),
            run_time=frames(16),
            rate_func=rf.ease_out_cubic,
        )

        def anim_b_curve(_mob: Mobject, alpha: float) -> None:
            k = min(len(back) - 1, round(alpha * (len(back) - 1)))
            solid_pts = [b_pts[i] for i in range(k + 1) if len(back[i].intervals) == 1]
            split_pts = [b_pts[i] for i in range(k + 1) if len(back[i].intervals) > 1]
            set_polyline(grow_solid, solid_pts)
            if solid_pts and split_pts:
                set_polyline(grow_split, [solid_pts[-1], *split_pts])
            else:
                set_polyline(grow_split, split_pts)
            grow_dot.move_to(b_pts[k])

        def anim_b_card(mob: Mobject, alpha: float) -> None:
            k = min(len(back) - 1, round(alpha * (len(back) - 1)))
            st = back[k]
            mob.become(insn_card(st.line_no, len(insns), st.insn, True, 1.06))

        def anim_b_bar(mob: Mobject, alpha: float) -> None:
            k = min(len(back) - 1, round(alpha * (len(back) - 1)))
            st = back[k]
            col = GREEN if len(st.intervals) > 1 else COLORS["b"]
            mob.become(build_barcode(st, avail_w - 0.35, 0.30, -0.96, col))

        def anim_b_counter(mob: Mobject, alpha: float) -> None:
            k = min(len(back) - 1, round(alpha * (len(back) - 1)))
            snap(mob, str(back[k].count), size, where)

        chime(self, 0, 0, 1, 24)
        self.play(
            UpdateFromAlphaFunc(growth_group, anim_b_curve),
            UpdateFromAlphaFunc(rev_card, anim_b_card),
            UpdateFromAlphaFunc(barcode, anim_b_bar),
            UpdateFromAlphaFunc(counter, anim_b_counter),
            run_time=6.4,
            rate_func=rf.linear,
        )
        chime(self, 1, 0, 1, 70)
        self.play(
            reading(counter, str(p2_answer), size, where),
            Transform(note, say("valid starting location IDs")),
            run_time=frames(16),
            rate_func=rf.ease_out_cubic,
        )
        self.wait(1.4)
