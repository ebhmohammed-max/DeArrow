"""Shape and rasterise Sinhala text with HarfBuzz + FreeType.

Why this exists: Pillow in this sandbox is built without Raqm, so
ImageDraw.text() falls back to a one-glyph-per-codepoint layout. On Sinhala
that is not cosmetic -- pre-base vowels (ෙ ො ේ ෝ) get drawn *after* the
consonant they belong to and conjuncts never form, which is how "හැදුවේ" came
out as "හැදුවේ" and "ඇදගෙන" as "ඇදුගෙන" in the EP01 attempts.

HarfBuzz does the same shaping a browser does, so the glyphs here are the ones
the viewer sees in the title, the description, or a phone keyboard.

Latin, digits and punctuation go through the same run, so "වසර 2,000" keeps the
right metrics without a second font.
"""
from __future__ import annotations

import freetype as ft
import uharfbuzz as hb
from PIL import Image


class Typeface:
    """One font instance at one pixel size, optional variable-font weight."""

    def __init__(self, path: str, size: int, weight: int | None = None, index: int = 0):
        self.path = path
        self.size = size
        self.tracking = 0.0
        blob = hb.Blob.from_file_path(path)
        self.hbface = hb.Face(blob, index)
        self.hbfont = hb.Font(self.hbface)
        self.hbfont.scale = (size * 64, size * 64)
        self.face = ft.Face(path, index)
        self.face.set_char_size(size * 64)
        if weight is not None:
            try:
                self.face.set_var_design_coords([weight])
            except Exception:
                pass  # static face: weight is baked in
            try:
                self.hbfont.set_variations({"wght": weight})
            except Exception:
                pass
        self._cache: dict[int, tuple] = {}
        self.ascender = int(self.face.size.ascender / 64)
        self.descender = int(abs(self.face.size.descender) / 64)

    # -- glyph bitmaps -----------------------------------------------------
    def _glyph(self, gid: int):
        rec = self._cache.get(gid)
        if rec is not None:
            return rec
        self.face.load_glyph(gid, ft.FT_LOAD_RENDER | ft.FT_LOAD_TARGET_NORMAL)
        slot = self.face.glyph
        bm = slot.bitmap
        mask = None
        if bm.width and bm.rows:
            mask = Image.frombytes("L", (bm.width, bm.rows), bytes(bm.buffer))
        rec = (mask, slot.bitmap_left, slot.bitmap_top)
        self._cache[gid] = rec
        return rec

    # -- metrics -----------------------------------------------------------
    def shaped(self, text: str):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hbfont, buf)
        pen = 0.0
        out = []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            out.append((info.codepoint, pen + pos.x_offset / 64.0, pos.y_offset / 64.0))
            pen += pos.x_advance / 64.0 + self.tracking
        return out, pen - (self.tracking if out else 0)

    def measure(self, text: str) -> float:
        return self.shaped(text)[1]

    # -- raster ------------------------------------------------------------
    def mask(self, text: str, pad: int | None = None):
        """Return (L mask, advance width, baseline from top of mask)."""
        glyphs, advance = self.shaped(text)
        pad = self.size if pad is None else pad
        asc, desc = self.ascender, self.descender
        w = max(1, int(advance) + pad * 2)
        h = asc + desc + pad * 2
        mask = Image.new("L", (w, h), 0)
        base = pad + asc
        for gid, x, y in glyphs:
            bmp, left, top = self._glyph(gid)
            if bmp is None:
                continue
            mask.paste(bmp, (int(round(pad + x + left)), int(round(base - top - y))), bmp)
        return mask, int(advance), base

    def render(self, text: str, fill=(255, 255, 255, 255), pad: int | None = None):
        mask, advance, base = self.mask(text, pad)
        rgba = Image.new("RGBA", mask.size, fill)
        rgba.putalpha(mask)
        return rgba, advance, base


def gold_gradient(mask: Image.Image, top=(255, 243, 214), bottom=(201, 143, 44)) -> Image.Image:
    """Metallic gold fill for a text mask -- the channel accent."""
    w, h = mask.size
    grad = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        grad.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    out = grad.resize((w, h)).convert("RGBA")
    out.putalpha(mask)
    return out


def wrap(text: str, face: Typeface, max_w: float) -> list[str]:
    """Greedy wrap on spaces; Sinhala words are space-separated like Latin."""
    words, lines, cur = text.split(), [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if face.measure(trial) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines
