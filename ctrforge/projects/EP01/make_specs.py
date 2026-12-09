#!/usr/bin/env python3
"""Generate the ten EP01 thumbnail specs (base art + type + devices)."""
import json
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "specs")
os.makedirs(OUT, exist_ok=True)

YELLOW = "#FFE100"
WHITE = "#FFFFFF"
RED = "#FF2D2D"
BLACK = "#000000"


def L(text, size, x, y, fill, font="Anton", stroke_px=0.010, max_w=0.50,
      anchor="nw", gap=0.02, upper=True):
    return {"text": text, "font": font, "size": size, "x": x, "y": y, "anchor": anchor,
            "fill": fill, "stroke": BLACK, "stroke_px": stroke_px, "shadow": True,
            "uppercase": upper, "max_w": max_w, "line_gap": gap}


specs = {
    # T01 — Impossible lift / scale. Number + 3 words.
    "T01_25_ton": {
        "base": "../art/t01.png",
        "layers": [L("25 TON", 19, 0.045, 0.06, YELLOW, max_w=0.46),
                   L("BUILT BY HAND", 5.6, 0.048, 0.40, WHITE,
                     font="Poppins-ExtraBold", stroke_px=0.005, max_w=0.44)],
    },
    # T02 — What lies beneath. One word.
    "T02_beneath": {
        "base": "../art/t02.png",
        "layers": [L("BENEATH", 15, 0.045, 0.30, WHITE, max_w=0.42),
                   L("THE STONES", 5.4, 0.048, 0.50, "#7CF7C8",
                     font="Poppins-ExtraBold", stroke_px=0.005, max_w=0.42)],
    },
    # T03 — Who? + highlight device.
    "T03_who": {
        "base": "../art/t03.png",
        "layers": [L("WHO?", 22, 0.045, 0.14, YELLOW, max_w=0.40)],
        "devices": [{"type": "circle", "cx": 0.60, "cy": 0.60, "rx": 0.20, "ry": 0.26,
                     "color": RED, "width": 0.006}],
    },
    # T04 — The haul. Number + 2 words.
    "T04_250km": {
        "base": "../art/t04.png",
        "layers": [L("250 KM", 18, 0.045, 0.08, YELLOW, max_w=0.42),
                   L("NO ROADS", 5.8, 0.048, 0.42, WHITE,
                     font="Poppins-ExtraBold", stroke_px=0.005, max_w=0.40)],
    },
    # T05 — The scan. Number + word.
    "T05_56_pits": {
        "base": "../art/t05.png",
        "layers": [L("56", 23, 0.045, 0.10, WHITE, max_w=0.22),
                   L("HIDDEN PITS", 5.8, 0.048, 0.50, YELLOW,
                     font="Poppins-ExtraBold", stroke_px=0.005, max_w=0.38)],
        "devices": [{"type": "arrow", "x1": 0.40, "y1": 0.60, "x2": 0.52, "y2": 0.52,
                     "color": RED, "width": 0.007, "head": 0.05}],
    },
    # T06 — Scotland. Two words.
    "T06_scotland": {
        "base": "../art/t06.png",
        "layers": [L("FROM", 9, 0.045, 0.16, WHITE, max_w=0.30),
                   L("SCOTLAND", 12.5, 0.045, 0.27, YELLOW, max_w=0.40)],
    },
    # T07 — Hybrid scale + journey. Two numbers.
    "T07_two_numbers": {
        "base": "../art/t07.png",
        "layers": [L("700 KM", 16, 0.045, 0.07, WHITE, max_w=0.40),
                   L("25 TON", 16, 0.045, 0.29, YELLOW, max_w=0.40),
                   L("HOW?", 6.4, 0.048, 0.55, "#FF6B4A",
                     font="Poppins-ExtraBold", stroke_px=0.005, max_w=0.30)],
    },
    # T08 — The grave. Two words.
    "T08_buried": {
        "base": "../art/t08.png",
        "layers": [L("BURIED", 15, 0.045, 0.22, WHITE, max_w=0.40),
                   L("4,500 YEARS", 5.8, 0.048, 0.44, YELLOW,
                     font="Poppins-ExtraBold", stroke_px=0.005, max_w=0.40)],
    },
    # T09 — BREAKOUT. Solstice, one word, no outline noise.
    "T09_aligned": {
        "base": "../art/t09.png",
        "layers": [L("ALIGNED", 16, 0.045, 0.30, WHITE, max_w=0.40),
                   L("ONE MORNING", 5.4, 0.048, 0.52, "#FFC24A",
                     font="Poppins-ExtraBold", stroke_px=0.005, max_w=0.38)],
    },
    # T10 — BREAKOUT / channel signature. Brand lockup, no hook text.
    "T10_signature": {
        "base": "../art/t10.png",
        "layers": [L("ANAWARANAYA", 4.6, 0.045, 0.06, "#E8E2D6",
                     font="BebasNeue", stroke_px=0.002, max_w=0.34),
                   L("EP 01", 4.2, 0.045, 0.855, RED,
                     font="BebasNeue", stroke_px=0.002, max_w=0.20)],
    },
}

for name, spec in specs.items():
    spec["name"] = name
    with open(os.path.join(OUT, name + ".json"), "w") as f:
        json.dump(spec, f, indent=2, ensure_ascii=False)
    print("spec:", name)
