"""Build a 1280x720 thumbnail in the reference house style, with Sinhala type.

The recipe is lifted from the sibling channel's pipeline (claude-watch,
production/*/render/thumbnail.py), which is the look that is performing:

  * a full-bleed photographic plate, one subject, graded hard
  * a dark gradient from the left so type has somewhere to live -- no flat bar
  * a small gold kicker sentence with a hairline rule under it
  * a 2-3 line headline, heavy grotesque, tight leading, one line in gold
  * the number / date as the curiosity hook, small, gold
  * a tiny honesty label top-right, and nothing else
  * export 1280x720 plus a 320 px preview, because that is the size feeds show

What differs here: the type is Sinhala, so it is shaped through HarfBuzz (see
sinhala_type.py) rather than ImageDraw.text, the leading is looser than the
Latin original because Sinhala carries marks above and below the x-height, and
every line is auto-fitted to the text column so nothing can clip off the edge.

Layout is computed, not hand-placed: give it copy and it will position the
kicker, the rule, the headline and the note so they cannot collide.

Usage:
    python plate.py spec.json [--check]
"""
from __future__ import annotations

import json
import os
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sinhala_type import Typeface, gold_gradient, wrap  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(ROOT, "ctrforge/fonts")
SINHALA = os.path.join(FONTS, "NotoSansSinhala-var.ttf")

W, H = 1280, 720
WHITE = (255, 255, 255)
GOLD_T, GOLD_B = (255, 209, 128), (230, 157, 42)
RULE = (247, 184, 78)

DEFAULTS = {
    "text_x": 60,
    "kick_y": 84,
    "kick_size": 36,
    "fit_width": 604,
    "size": 118,
    "min_size": 46,
    "pitch": 1.14,
    "note_size": 46,
    "label": "නිරූපණයකි",
    "label_size": 16,
    "contrast": 1.32,
    "bright": 10,
    "sharpen": 80,
    "scrim": 0.86,
    "scrim_reach": 0.62,
    "head_weight": 800,
}


def cover(im, w, h, fx=0.5, fy=0.5, zoom=1.0):
    s = max(w / im.width, h / im.height) * zoom
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = int((im.width - w) * fx), int((im.height - h) * fy)
    return im.crop((x, y, x + w, y + h))


def grade(im, contrast, bright, sharpen):
    im = ImageEnhance.Color(im).enhance(1.06)
    im = im.filter(ImageFilter.UnsharpMask(radius=2.2, percent=sharpen, threshold=2))
    lut = [max(0, min(255, int((v - 128) * contrast + 128 + bright))) for v in range(256)]
    return im.point(lut * 3)


def scrim(im, strength, reach):
    """Left-edge gradient. Type gets its own darkness; the subject stays clean."""
    grad = Image.new("L", (W, 1))
    for x in range(W):
        t = max(0.0, 1 - x / (W * reach))
        grad.putpixel((x, 0), int(255 * strength * t ** 1.35))
    return Image.composite(Image.new("RGB", (W, H), (5, 8, 13)), im,
                           grad.resize((W, H), Image.BILINEAR))


def gold(mask):
    w, h = mask.size
    col = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        col.putpixel((0, y), tuple(int(GOLD_T[i] + (GOLD_B[i] - GOLD_T[i]) * t) for i in range(3)))
    out = col.resize((w, h)).convert("RGBA")
    out.putalpha(mask)
    return out


def solid(mask, rgb):
    out = Image.new("RGBA", mask.size, tuple(rgb) + (255,))
    out.putalpha(mask)
    return out


def shadowed(img, blur=12, alpha=205, dy=5):
    a = img.getchannel("A").filter(ImageFilter.GaussianBlur(blur))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.putalpha(a.point(lambda v: int(v * alpha / 255)))
    out = Image.new("RGBA", (img.width, img.height + dy), (0, 0, 0, 0))
    out.alpha_composite(sh, (0, dy))
    out.alpha_composite(img, (0, 0))
    return out


def face(size, weight=None):
    return Typeface(SINHALA, int(size), weight=weight)


def fit_line(texts, max_w, start, floor, weight):
    size = start
    while size > floor and max(face(size, weight).measure(t) for t in texts) > max_w:
        size -= 2
    return size


def line(text, size, weight, colour, stroke=3):
    """One shaped line, cropped to its ink. Returns (rgba, baseline_from_top).

    The dark outline is what keeps gold legible over sunlit sand: on the
    reference channel's plates the ground under the type is near black, on a
    desert plate it is mid-brown, so the letterform needs its own edge.
    """
    f = face(size, weight)
    mask, _, base = f.mask(text)
    img = gold(mask) if colour == "gold" else solid(mask, WHITE if colour == "white" else (218, 218, 218))
    if stroke:
        pad = stroke + 2
        out = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
        edge = mask.filter(ImageFilter.MaxFilter(stroke * 2 + 1)).point(lambda v: int(v * 0.72))
        ring = Image.new("RGBA", mask.size, (6, 6, 8, 255))
        ring.putalpha(edge)
        out.alpha_composite(ring, (pad, pad))
        out.alpha_composite(img, (pad, pad))
        img = out
        base += pad
    box = img.getbbox()
    if not box:
        return img, base
    return img.crop(box), base - box[1]


def stack(rows, size, pitch, weight):
    """Rows = [(text, colour)] -> one RGBA block cropped to its ink."""
    lead = int(size * pitch)
    parts = [line(t, size, weight, c) for t, c in rows]
    w = max(img.width for img, _ in parts)
    h = parts[0][1] + lead * (len(parts) - 1) + max(img.height - b for img, b in parts)
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for i, (img, base) in enumerate(parts):
        canvas.alpha_composite(img, (0, parts[0][1] + i * lead - base))
    return canvas.crop(canvas.getbbox())


def build(spec: dict, check=False) -> str:
    s = {**DEFAULTS, **spec}
    im = cover(Image.open(s["src"]).convert("RGB"), W, H,
               s.get("fx", 0.5), s.get("fy", 0.5), s.get("zoom", 1.0))
    im = grade(im, s["contrast"], s["bright"], s["sharpen"])
    im = scrim(im, s["scrim"], s["scrim_reach"]).convert("RGBA")
    draw = ImageDraw.Draw(im, "RGBA")

    rows = [(ln if isinstance(ln, str) else ln["text"],
             "gold" if isinstance(ln, str) else ln.get("colour", "white")) for ln in s["lines"]]
    if s.get("wrap"):
        wrapped = wrap(" ".join(t for t, _ in rows), face(s["size"], s["head_weight"]), s["fit_width"])
        rows = [(t, "white") for t in wrapped[:-1]] + [(wrapped[-1], "gold")]

    x = s["text_x"]
    y = s["kick_y"]

    if s.get("kicker"):
        ks = s["kick_size"]
        kimg, kbase = line(s["kicker"], ks, s.get("kick_weight", 600), "gold")
        im.alpha_composite(shadowed(kimg, blur=7, alpha=180, dy=2), (x, y))
        k_bottom = y + kimg.height
        rule_y = k_bottom + int(ks * 0.34)
        draw.line([(x, rule_y), (x + min(kimg.width, 520), rule_y)], fill=RULE + (205,), width=3)
        y = rule_y + int(ks * 0.62)

    size = fit_line([t for t, _ in rows], s["fit_width"], s["size"], s["min_size"], s["head_weight"])
    head = shadowed(stack(rows, size, s["pitch"], s["head_weight"]))
    im.alpha_composite(head, (x, y))
    bottom = y + head.height

    if s.get("note"):
        ns = s["note_size"]
        nimg, _ = line(s["note"], ns, s.get("note_weight", 700), "gold")
        note = shadowed(nimg, blur=8, alpha=185, dy=3)
        note_y = bottom + int(ns * 0.30)
        if note_y + note.height > H - 28:      # keep it off the bottom edge
            note_y = H - 28 - note.height
        im.alpha_composite(note, (x, note_y))

    if s.get("label"):
        lf = face(s["label_size"], 500)
        lmask, _, _ = lf.mask(s["label"])
        box = lmask.getbbox() or (0, 0, lmask.width, lmask.height)
        glyphs = solid(lmask.crop(box), (228, 228, 228))
        padx, pady = 13, 7
        bw, bh = glyphs.width + padx * 2, glyphs.height + pady * 2
        lab = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        ImageDraw.Draw(lab).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=6,
                                             fill=(8, 10, 14, 175))
        lab.alpha_composite(glyphs, (padx, pady))
        im.alpha_composite(lab, (W - bw - 22, 22))

    out_dir = s.get("out_dir", os.path.dirname(s["src"]))
    os.makedirs(out_dir, exist_ok=True)
    name = s.get("name", "thumbnail")
    final = im.convert("RGB")
    out = os.path.join(out_dir, f"{name}-1280x720.jpg")
    final.save(out, quality=93, optimize=True, subsampling=0)
    final.resize((320, 180), Image.LANCZOS).save(
        os.path.join(out_dir, f"{name}-preview-320.jpg"), quality=90)

    if check:
        print(f"  size {size}px | ink block {head.width}x{head.height} y={y}..{bottom} "
              f"| right x={x + head.width} (limit {W - 30})")
        if x + head.width > W - 30:
            print("  WARN: headline off the right edge")
        if bottom > H - 20:
            print("  WARN: headline past the bottom edge")
        if s.get("note") and bottom + 40 > H - 20:
            print("  WARN: note collides with the bottom edge")
    return out


if __name__ == "__main__":
    with open(sys.argv[1]) as fh:
        spec = json.load(fh)
    print("wrote", build(spec, check="--check" in sys.argv))
