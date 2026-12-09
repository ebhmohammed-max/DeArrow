#!/usr/bin/env python3
"""CTR FORGE production harness — ImageMagick 6 based.

Subcommands
  compose  build a 2560x1440 master + 1280x720 final from a base image + a JSON text spec
  qa       contact sheet + tiny (160x90 / 120x68) + grayscale + blur + mock feed (light/dark)
  score    apply the 100-point scorecard, the delivery gate and the recommendation gate

Everything writes into --out (default ./ctrforge/out/<run>).

Text spec shape (JSON)
{
  "base": "art/t04.png",
  "name": "T04",
  "layers": [
    {"text": "THE $2,000 TRAP", "font": "Anton", "size": 12.5,
     "x": 0.06, "y": 0.12, "anchor": "nw",
     "fill": "#FFE100", "stroke": "#000000", "stroke_px": 0.055,
     "shadow": true, "uppercase": true, "max_w": 0.88, "line_gap": 0.14}
  ],
  "devices": [
    {"type": "circle", "cx": 0.72, "cy": 0.42, "rx": 0.16, "ry": 0.11,
     "color": "#FF2D2D", "width": 0.008}
  ]
}
`size` is a percentage of output height; `stroke_px`/`width` are fractions of output height;
positions are fractions of width/height. So a spec renders identically at 2560x1440 and 1280x720.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "fonts")
DEFAULT_FONT = "Anton"
FALLBACK_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MASTER_W, MASTER_H = 2560, 1440
FINAL_W, FINAL_H = 1280, 720


# ---------------------------------------------------------------- shell helpers
def run(cmd, check=True):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if check and p.returncode != 0:
        raise RuntimeError(f"command failed: {' '.join(cmd[:6])}...\n{p.stderr[:800]}")
    return p.stdout


def font_path(name):
    if not name:
        name = DEFAULT_FONT
    for cand in (name, f"{name}.ttf", f"{name.replace(' ', '')}.ttf"):
        p = os.path.join(FONT_DIR, cand)
        if os.path.exists(p):
            return p
    p = os.path.join(FONT_DIR, f"{name}.ttf")
    for f in os.listdir(FONT_DIR) if os.path.isdir(FONT_DIR) else []:
        if f.lower().startswith(name.lower().split("-")[0]) and f.lower().endswith(".ttf"):
            return os.path.join(FONT_DIR, f)
    if os.path.exists(FALLBACK_FONT):
        return FALLBACK_FONT
    return "DejaVu-Sans-Bold"


def measure(text, font, size):
    out = run(["convert", "-font", font, "-pointsize", str(int(size)),
               "label:" + text, "-format", "%w %h", "info:"])
    w, h = out.split()
    return int(w), int(h)


# ---------------------------------------------------------------- text rendering
def render_text_layer(layer, out_h, out_w, workdir, idx):
    """Return a transparent PNG for one text layer, with a true outer stroke and a soft shadow.

    Stroke is drawn as a hollow pass *behind* the filled glyphs, so heavy outlines thicken the
    letterform outward instead of eating the fill.
    """
    text = layer["text"]
    if layer.get("uppercase", False):
        text = text.upper()
    font = font_path(layer.get("font"))
    size = max(8, int(layer.get("size", 9) / 100.0 * out_h))  # size is % of output height
    fill = layer.get("fill", "#FFFFFF")
    stroke = layer.get("stroke", "#000000")
    stroke_px = layer.get("stroke_px", 0.0) * out_h
    max_w = layer.get("max_w", 0.92) * out_w

    lines = text.split("\n")
    while True:  # auto-fit width
        sizes = [measure(ln or " ", font, size) for ln in lines]
        widest = max(s[0] for s in sizes)
        if widest + stroke_px * 2 <= max_w or size <= 12:
            break
        size = int(size * max_w / (widest + stroke_px * 2) * 0.99)

    gap = int(layer.get("line_gap", 0.10) * size)
    tiles = []
    for i, ln in enumerate(lines):
        key = os.path.join(workdir, f"l{idx}_{i}")
        base = key + "_x"
        run(["convert", "-background", "none", "-font", font, "-pointsize", str(size),
             "-fill", fill, "-stroke", "none", "label:" + (ln or ""), key + "_fill.png"])
        if stroke_px > 0:
            pad = int(stroke_px) + 3
            run(["convert", "-background", "none", "-font", font, "-pointsize", str(size),
                 "-fill", fill, "-stroke", stroke, "-strokewidth", f"{stroke_px:.1f}",
                 "label:" + (ln or ""), key + "_st.png"])
            run(["convert", key + "_st.png", "-bordercolor", "none", "-border", str(pad),
                 key + "_pad.png"])
            run(["convert", key + "_pad.png", key + "_fill.png", "-gravity", "center",
                 "-composite", base + ".png"])
        else:
            run(["convert", key + "_fill.png", "-bordercolor", "none", "-border", "3",
                 base + ".png"])
        tiles.append(base + ".png")

    dims = [(int(run(["identify", "-format", "%w", t]).strip()),
             int(run(["identify", "-format", "%h", t]).strip())) for t in tiles]
    canvas_w = max(d[0] for d in dims)
    total_h = sum(d[1] for d in dims) + gap * (len(dims) - 1)

    body = os.path.join(workdir, f"body_{idx}.png")
    cmd = ["convert", "-size", f"{canvas_w}x{total_h}", "-background", "none", "xc:none"]
    y = 0
    for t, (_w, h) in zip(tiles, dims):
        cmd += [t, "-gravity", "center", "-geometry", f"+0+{y - (total_h // 2) + (h // 2)}",
                "-composite"]
        y += h + gap
    run(cmd + [body])

    if not layer.get("shadow", True):
        return body

    drop = max(2, int(layer.get("shadow_drop", 0.008) * out_h))
    sigma = max(2, int(layer.get("shadow_blur", 0.008) * out_h))
    shadow = os.path.join(workdir, f"shadow_{idx}.png")
    run(["convert", body, "-channel", "RGB", "-fill", "#000000", "-colorize", "100",
         "+channel", "-channel", "A", "-blur", f"0x{sigma}", "-evaluate", "multiply",
         "0.85", "+channel", shadow])

    layer_png = os.path.join(workdir, f"layer_{idx}.png")
    run(["convert", "-size", f"{canvas_w + 2 * drop}x{total_h + 2 * drop}",
         "-background", "none", "xc:none",
         shadow, "-geometry", f"+{drop}+{drop}", "-composite",
         body, "-geometry", f"+{drop}+{drop}", "-composite", layer_png])
    return layer_png


def place(layer_png, canvas, x, y, anchor):
    """Composite layer_png onto canvas (in place) at fractional position with anchor."""
    w = int(run(["identify", "-format", "%w", layer_png]).strip())
    h = int(run(["identify", "-format", "%h", layer_png]).strip())
    cw = int(run(["identify", "-format", "%w", canvas]).strip())
    ch = int(run(["identify", "-format", "%h", canvas]).strip())
    ax, ay = anchor[0], anchor[1]
    px = int(x * cw) - (w // 2 if ax == "c" else (w if ax == "e" else 0))
    py = int(y * ch) - (h // 2 if ay == "c" else (h if ay == "s" else 0))
    run(["convert", canvas, layer_png, "-geometry", f"+{px}+{py}", "-composite", canvas])


def draw_devices(canvas, devices):
    for d in devices:
        kind = d["type"]
        color = d.get("color", "#FF2D2D")
        w = d.get("width", 0.008)
        cw = int(run(["identify", "-format", "%w", canvas]).strip())
        ch = int(run(["identify", "-format", "%h", canvas]).strip())
        sw = max(2, int(w * ch))
        if kind == "circle":
            cx, cy = d["cx"] * cw, d["cy"] * ch
            rx, ry = d.get("rx", 0.15) * cw, d.get("ry", 0.15) * ch
            draw = (f"fill none stroke {color} stroke-width {sw} "
                    f"ellipse {cx:.0f},{cy:.0f} {rx:.0f},{ry:.0f} 0,360")
        elif kind == "box":
            x, y = d["x"] * cw, d["y"] * ch
            bw, bh = d["w"] * cw, d["h"] * ch
            draw = f"fill none stroke {color} stroke-width {sw} rectangle {x:.0f},{y:.0f} {x+bw:.0f},{y+bh:.0f}"
        elif kind == "arrow":
            x1, y1 = d["x1"] * cw, d["y1"] * ch
            x2, y2 = d["x2"] * cw, d["y2"] * ch
            head = d.get("head", 0.05) * ch
            draw = (f"fill {color} stroke {color} stroke-width {sw} "
                    f"line {x1:.0f},{y1:.0f} {x2:.0f},{y2:.0f} "
                    f"polygon {x2:.0f},{y2:.0f} {x2-head*0.5:.0f},{y2-head:.0f} {x2+head*0.5:.0f},{y2-head:.0f}")
        elif kind == "band":
            x, y = d["x"] * cw, d["y"] * ch
            bw, bh = d["w"] * cw, d["h"] * ch
            draw = f"fill {color} rectangle {x:.0f},{y:.0f} {x+bw:.0f},{y+bh:.0f}"
        else:
            continue
        run(["convert", canvas, "-fill", "none", "-stroke", color, "-strokewidth", str(sw),
             "-draw", draw, canvas])


# ---------------------------------------------------------------- compose
def compose(spec_path, outdir):
    with open(spec_path) as f:
        spec = json.load(f)
    name = spec.get("name") or os.path.splitext(os.path.basename(spec_path))[0]
    work = os.path.join(outdir, "_working", name)
    os.makedirs(work, exist_ok=True)
    os.makedirs(os.path.join(outdir, "masters"), exist_ok=True)
    os.makedirs(os.path.join(outdir, "finals"), exist_ok=True)

    base = spec["base"]
    if not os.path.isabs(base):
        base = os.path.join(os.path.dirname(os.path.abspath(spec_path)), base)
    if not os.path.exists(base):
        raise SystemExit(f"base art not found: {base}")

    master = os.path.join(work, f"{name}_master.png")
    # cover-crop base art to 16:9 at master size
    run(["convert", base, "-resize", f"{MASTER_W}x{MASTER_H}^", "-gravity", "center",
         "-extent", f"{MASTER_W}x{MASTER_H}", "-colorspace", "sRGB", master])

    for i, layer in enumerate(spec.get("layers", [])):
        lp = render_text_layer(layer, MASTER_H, MASTER_W, work, i)
        place(lp, master, layer["x"], layer["y"],
              layer.get("anchor", "nw"))

    if spec.get("devices"):
        draw_devices(master, spec["devices"])

    master_jpg = os.path.join(outdir, "masters", f"{name}_master.jpg")
    run(["convert", master, "-quality", "92", master_jpg])

    final = os.path.join(outdir, "finals", f"{name}.jpg")
    run(["convert", master, "-resize", f"{FINAL_W}x{FINAL_H}!", "-quality", "90",
         "-strip", "-interlace", "Plane", final])

    size_kb = os.path.getsize(final) / 1024
    print(f"compose {name}: master {MASTER_W}x{MASTER_H} -> {final} ({size_kb:.0f} KB)")
    if size_kb > 1950:
        print("  WARNING: over YouTube's ~2 MB thumbnail limit")
    return final


# ---------------------------------------------------------------- QA
def qa(outdir, competitors=None, label=None):
    finals_dir = os.path.join(outdir, "finals")
    files = sorted(f for f in os.listdir(finals_dir) if f.lower().endswith((".jpg", ".png")))
    if not files:
        raise SystemExit(f"no finals in {finals_dir}")
    qa_dir = os.path.join(outdir, "QA_Tests")
    os.makedirs(qa_dir, exist_ok=True)

    labeled = []
    for f in files:
        src = os.path.join(finals_dir, f)
        dst = os.path.join(qa_dir, f"_lbl_{f}")
        run(["convert", src, "-background", "#111111", "-fill", "#00E5FF",
             "-font", "DejaVu-Sans-Bold", "-pointsize", "34", "-gravity", "south",
             "-splice", "0x46", "-annotate", "+0+8", os.path.splitext(f)[0], dst])
        labeled.append(dst)

    sheet = os.path.join(qa_dir, "contact_sheet.jpg")
    run(["montage"] + labeled + ["-tile", "2x", "-geometry", "+8+8",
                                  "-background", "#1a1a1a", "-quality", "90", sheet])

    tiny_dir = os.path.join(qa_dir, "tiny")
    os.makedirs(tiny_dir, exist_ok=True)
    for w, h in ((160, 90), (120, 68)):
        row = []
        for f in files:
            src = os.path.join(finals_dir, f)
            dst = os.path.join(tiny_dir, f"{w}x{h}_{f}")
            run(["convert", src, "-resize", f"{w}x{h}!", dst])
            row.append(dst)
        sheet_t = os.path.join(qa_dir, f"tiny_{w}x{h}.jpg")
        run(["montage"] + row + ["-tile", "5x", "-geometry", "+4+4",
                                  "-background", "#0d0d0d", "-quality", "95", sheet_t])

    gray = []
    for f in files:
        dst = os.path.join(qa_dir, "gray_" + f)
        run(["convert", os.path.join(finals_dir, f), "-colorspace", "Gray",
             "-colorspace", "sRGB", "-resize", "640x360", dst])
        gray.append(dst)
    run(["montage"] + gray + ["-tile", "5x", "-geometry", "+4+4",
                               "-background", "#000000", "-quality", "90",
                               os.path.join(qa_dir, "grayscale.jpg")])

    blur = []
    for f in files:
        dst = os.path.join(qa_dir, "blur_" + f)
        run(["convert", os.path.join(finals_dir, f), "-resize", "640x360",
             "-blur", "0x9", dst])
        blur.append(dst)
    run(["montage"] + blur + ["-tile", "5x", "-geometry", "+4+4",
                               "-background", "#000000", "-quality", "90",
                               os.path.join(qa_dir, "blur.jpg")])

    feed_note = "no competitor thumbs supplied — feed simulation skipped (pass --competitors DIR)"
    if competitors and os.path.isdir(competitors):
        pool = [os.path.join(competitors, c) for c in sorted(os.listdir(competitors))
                if c.lower().endswith((".jpg", ".png", ".jpeg"))]
        if pool:
            for mode, bg, fg, sub in (("light", "#ffffff", "#0f0f0f", "#606060"),
                                      ("dark", "#0f0f0f", "#f1f1f1", "#aaaaaa")):
                for size, cols, tw in (("desktop", 4, 320), ("mobile", 2, 175)):
                    tiles = []
                    mixed = []
                    for i, f in enumerate(files):
                        mixed.append(os.path.join(finals_dir, f))
                        if i < len(pool):
                            mixed.append(pool[i])
                    for j, src in enumerate(mixed):
                        tag = os.path.join(qa_dir, "_feed_%s_%s_%02d.png" % (mode, size, j))
                        title = "Your thumbnail" if src.startswith(finals_dir) else "Competitor"
                        run(["convert", src, "-resize", f"{tw}x{int(tw*9/16)}!",
                             "-background", bg, "-gravity", "north", "-splice", "0x0",
                             "-bordercolor", bg, "-border", "0",
                             tag])
                        tiles.append(tag)
                    out = os.path.join(qa_dir, f"feed_{mode}_{size}.jpg")
                    run(["montage"] + tiles + ["-tile", f"{cols}x", "-geometry", "+10+34",
                                               "-background", bg, "-quality", "90", out])
            feed_note = "feed simulation built in light+dark, desktop+mobile"
    print(f"QA written to {qa_dir} ({len(files)} finals) — {feed_note}")


# ---------------------------------------------------------------- score
CRITERIA = [
    ("one_second_clarity", 15),
    ("curiosity_gap", 15),
    ("emotional_pull", 10),
    ("relevance_identity", 10),
    ("contrast_hierarchy", 10),
    ("mobile_legibility", 10),
    ("concept_proof", 10),
    ("feed_distinctiveness", 10),
    ("channel_fit", 5),
    ("credibility_production", 5),
]
RECOMMENDATION_GATE = 90
DELIVERY_GATE = 85


def score(path):
    with open(path) as f:
        data = json.load(f)
    rows = data["thumbnails"] if isinstance(data, dict) else data
    out = []
    for t in rows:
        total = 0.0
        weak = []
        for key, mx in CRITERIA:
            v = float(t.get("scores", {}).get(key, 0))
            v = max(0.0, min(mx, v))
            total += v
            if v < 0.7 * mx:
                weak.append(f"{key} {v:g}/{mx}")
        promise = str(t.get("promise_payoff", "")).upper().startswith("PASS")
        transform = str(t.get("transformation_test", "")).upper().startswith("PASS")
        gate = "PASS" if total >= DELIVERY_GATE else "FAIL"
        rec = total >= RECOMMENDATION_GATE and not weak and promise and transform
        out.append((t.get("id", "?"), t.get("name", ""), round(total, 1),
                    gate, "YES" if rec else "no", weak, promise, transform))
    out.sort(key=lambda r: -r[2])
    print(f"{'ID':4s} {'score':>5s} {'deliver':>8s} {'recommend':>9s}  concept")
    for r in out:
        print(f"{r[0]:4s} {r[2]:5.1f} {r[3]:>8s} {r[4]:>9s}  {r[1]}")
        if r[5]:
            print(f"       weak: {', '.join(r[5])}")
        if not r[6]:
            print("       promise-payoff: NOT PASS")
        if not r[7]:
            print("       transformation test: NOT PASS")
    bad = [r for r in out if r[3] == "FAIL"]
    if bad:
        print(f"\n{len(bad)} below the {DELIVERY_GATE} delivery gate — fix or replace before shipping.")
    top3 = [r for r in out if r[4] == "YES"][:3]
    if len(top3) < 3:
        print(f"Only {len(top3)} thumbnail(s) clear the {RECOMMENDATION_GATE} recommendation gate. "
              "Run the Mars Loop (max 3 passes) or swap in a stronger concept.")
    return 0


# ---------------------------------------------------------------- cli
def main():
    ap = argparse.ArgumentParser(description="CTR FORGE harness")
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("compose")
    c.add_argument("spec")
    c.add_argument("--out", default=os.path.join(HERE, "out", "run"))

    q = sub.add_parser("qa")
    q.add_argument("--out", default=os.path.join(HERE, "out", "run"))
    q.add_argument("--competitors", default=None)

    s = sub.add_parser("score")
    s.add_argument("scores")

    a = ap.parse_args()
    if a.cmd == "compose":
        compose(a.spec, a.out)
    elif a.cmd == "qa":
        qa(a.out, a.competitors)
    elif a.cmd == "score":
        return score(a.scores)
    return 0


if __name__ == "__main__":
    sys.exit(main())
