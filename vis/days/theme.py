import math
import struct
import wave
from pathlib import Path

from manim import DOWN, UP, Text, VGroup, config

BG = "#000000"
INK = "#F4EFE6"
MUTED = "#8E867A"
GREEN = "#00cc00"
TRACK = "#3C362E"
CLAY = "#A08A68"

COLORS = {
    "r": "#E15A4A",
    "o": "#E8923A",
    "y": "#E3C15A",
    "g": "#6FBF73",
    "b": "#4C8DDB",
    "v": "#A678D6",
}

config.background_color = BG


def text(body, size, color=INK, weight="NORMAL"):
    return Text(body, font_size=size, color=color, weight=weight)


def fit(mob, width):
    if mob.width > width:
        mob.scale(width / mob.width)

    return mob


# days draw in this band. the title and the answer stay outside it.
BAND_TOP = 1.42
BAND_BOTTOM = -1.5
NOTE_Y = -1.82


def frame(day, subtitle):
    kicker = text("Advent of Code 2026", 16, GREEN)
    title = text(day, 50)
    sub = text(subtitle, 22, MUTED)
    fit(sub, config.frame_width - 1.0)

    kicker.move_to(UP * 3.48)
    title.move_to(UP * 2.76)
    sub.move_to(UP * 2.08)

    header = VGroup(kicker, title, sub)
    counter = text("0", 58, weight="MEDIUM").move_to(DOWN * 2.4)
    caption = text("part 1", 20, MUTED).move_to(DOWN * 3.2)

    return header, counter, caption


def pace(i, n, slow, fast):
    if n <= 1:
        return slow

    return slow + (fast - slow) * (i / (n - 1))


TONES = [262, 294, 330, 392, 440, 494, 587]


def tone(n, lo, hi, ms=40):
    span = hi - lo
    t = 0 if span == 0 else (n - lo) / span
    t = min(1, max(0, t))
    freq = TONES[round(t * (len(TONES) - 1))]

    return blip(freq, ms)


def chime(scene, n, lo, hi, ms=40):
    # a cached play leaves skip_animations set, and that drops the next sound
    scene.renderer.skip_animations = False

    scene.add_sound(tone(n, lo, hi, ms))


def blip(freq, ms=45):
    folder = Path(__file__).resolve().parents[1] / "media" / "tones"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{freq}-{ms}.wav"

    if path.exists():
        return str(path)

    rate = 44100
    count = int(rate * ms / 1000)
    frames = bytearray()

    for i in range(count):
        env = math.exp(-5 * i / count)
        sample = int(0.22 * env * math.sin(2 * math.pi * freq * i / rate) * 32767)
        frames += struct.pack("<h", sample)

    with wave.open(str(path), "w") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(frames)

    return str(path)
