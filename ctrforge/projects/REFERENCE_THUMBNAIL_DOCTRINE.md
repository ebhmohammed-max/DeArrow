# The house style, decoded

Source: the sibling channel's pipeline, `ebhmohammed-max/claude-watch`, branch
`arena/fa436ec6-claude-watch`, `production/{rain,sleep,tailors}/render/thumbnail.py`
and the `kit/upload-kit.md` notes that explain the rebuilds. Read-only; nothing
in that repo was touched.

That channel's thumbnails are the ones performing, so this document records what
they actually do — mechanically, not impressionistically — and then how the same
recipe is reproduced here with Sinhala type.

---

## 1. What the reference actually does

**It is generated, not assembled.** No stock photo, no template, no Canva. Each
thumbnail starts from a *plate*: one photograph-like image, made for that
episode, of one subject, lit once. The clothing episode's plate is a close crop
of a stitched hide seam. The rain episode's is a lit shelter seen through rain.
The sleep episode's is a cave mouth at dusk.

**The type is drawn in code, on top of the plate.** Roughly 100 lines of Pillow
per episode, committed next to the picture so it can be rebuilt. Which means
every thumbnail in the channel is a *spec*, not a file: change the words, re-run,
get a new one in the same style. That is why the channel looks consistent and a
one-off Photoshop job never does.

**The exact recipe, in order:**

1. **Cover-crop** the plate to 1280×720 (`fx`/`fy` choose which part survives).
2. **Grade it hard:** unsharp mask, then a point curve of
   `(v − 128) × 1.22 + 118` — crush the blacks, hold the highlights, so the
   image reads as film rather than as a render.
3. **Vignette from the left**, a gradient composite to near-black with a
   `t^1.25` falloff over ~72% of the width. This, not a translucent bar, is what
   gives the type somewhere to live. The subject on the right stays untouched.
4. **Kicker:** one short sentence, 32–36 px, amber, with a 3 px rule underneath,
   at x=56, y≈96. It is always three short negatives or a bare year —
   `NO TAILOR. NO ZIP. NO BUTTON.` / `23,000 YEARS AGO`.
5. **Headline:** 2–3 lines, 76–96 px heavy grotesque, left-aligned at x≈56,
   leading equal to about one em (tight, lines almost touching), all white
   except **the last line, in amber**. It poses a problem —
   `WHAT DID THEY SEW IT WITH?` — and never summarises the episode.
6. **Disclosure:** a small grey label, top right, in a rounded dark pill:
   `Reconstruction, not a photograph of a find`. Small enough to cost nothing at
   feed size, specific enough to be true.
7. **Export** 1280×720 at q92–93 **plus a 320 px preview**, and look at the
   preview. The preview is the whole QA step. The 320 file is never uploaded.

**What it refuses to do** — this is as much of the style as the type is:
no red arrows, no circles, no shocked face, no fake evidence, no number that the
script cannot pay off. The pull is a question the viewer cannot answer plus a
subject they can recognise in a third of a second.

**Why the rebuilds worked.** Both channels' notes say the same thing: v1 was
"honest and unclickable — a wide grey landscape with a four-word headline, no
subject, no stakes". Every fix after that added *subject* and *problem*, never
loudness.

---

## 2. What does not transfer directly

| Reference | Here | Why |
|---|---|---|
| DejaVu Sans Bold via `ImageDraw.text` | HarfBuzz + FreeType shaping, Noto Sans Sinhala 800 | Pillow in this sandbox has no Raqm, so Sinhala pre-base vowels and conjuncts break — the exact failure that produced `හැදුවේ` and `ඇදුගෙන` in the EP01 attempts |
| leading = 1 em | leading ≈ 1.10 em | Sinhala carries marks above and below; one em collides them |
| amber on near-black | amber + 3 px dark outline + shadow | desert plates are mid-brown, so gold needs its own edge to hold |
| one em of type column ≈ 470–560 px | 560–600 px, auto-fitted | Sinhala words are long; auto-fit stops any line clipping off the right edge, which is what happened to `දැවැන්ත` in EP03 v1 |
| English disclosure text | `නිරූපණයකි` | audience is Sinhala-first; the qualifier must be readable to them |

---

## 3. The implementation here

```
ctrforge/tools/sinhala_type.py   HarfBuzz shaping + FreeType raster, gold gradient, wrap
ctrforge/tools/plate.py          the recipe above as a build step, driven by a JSON spec
ctrforge/projects/<EP>/v2/
    plates/    text-free source images (one per idea)
    specs/     one JSON per thumbnail: kicker, lines, colours, crop, grade
    kit/       <name>-1280x720.jpg + <name>-preview-320.jpg
```

Build one:

```
python3 ctrforge/tools/plate.py ctrforge/projects/EP03/v2/specs/t03.json --check
```

`--check` prints the fitted type size and the block's right and bottom edges and
warns if either would clip. It is the automated version of the thing that broke
twice by hand.

Install (the sandbox has no system Pillow and no Raqm build):

```
python3 -m venv .venv-ctr
.venv-ctr/bin/pip install pillow uharfbuzz freetype-py
```

Fonts in `ctrforge/fonts/`: `NotoSansSinhala-var.ttf` (weights 100–900 via
variable axis), `Anton-Regular.ttf`, `AbhayaLibre-ExtraBold.ttf`.

Spec fields: `src`, `name`, `out_dir`, `kicker`, `kick_size`, `lines`
(`[{text, colour: white|gold}]`), `size` (cap, auto-fits down), `fit_width`,
`pitch`, `zoom`/`fx`/`fy` (crop), `contrast`/`bright`/`sharpen`, `scrim`/
`scrim_reach`, `label`, `wrap`.

---

## 4. Why this is better than what we had

The v1 EP03 set baked Sinhala lettering *into* the image model's output. That
worked, but every string was a dice roll: three of nine plates needed a
regeneration, one had a stray gold band, one clipped a word, and none of them
could be re-worded without a fresh generation. It also forced a heavy 3-D gold
display face, because that is what image models produce when asked for "Sinhala
thumbnail text".

Now the plate is just a photograph, and the type is set. Which means:

- the plate is judged on subject and light alone, so it can be better art;
- copy changes cost one second, not one generation;
- the set is consistent by construction, because it is one function;
- a title/thumbnail mismatch can be fixed without touching the picture;
- the disclosure can actually be read, in Sinhala.

The trade is that the type has to be *right*, since nothing hides it: hence the
`--check` gate, the 320 px preview, and the outline that keeps gold off the sand.
