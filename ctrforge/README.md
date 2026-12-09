# CTR FORGE — local harness

Thumbnail production + QA tooling for the CTR FORGE workflow. Lives in this repo so every
turn starts from a working rig instead of a blank page.

## Capability matrix — verified 2026-12-09

| Capability | Status | How / evidence |
|---|---|---|
| YouTube search results (titles, channel, views, age, duration, video ID) | **WORKS** | `fetch_page` on `https://www.youtube.com/results?search_query=…` — ~20 results spread over 6–7 chunks |
| YouTube video metadata (views, likes, upload date, length, category, description, chapters) | **WORKS** | `fetch_page` on `https://www.youtube.com/watch?v=ID` |
| Video transcript | **WORKS** | returned inside the same watch-page fetch (`## Transcript`) |
| Channel recent uploads (titles + publish dates) | **WORKS** | `https://www.youtube.com/feeds/videos.xml?channel_id=UC…` |
| Channel upload grid with per-video view counts | **BLOCKED** | `youtube.com/@handle/videos` returns a JS shell with no cards; RSS omits `media:statistics` |
| Competitor thumbnail images (visual dissection) | **BLOCKED** | `i.ytimg.com` returns HTTP 500 to the page fetcher; sandbox shell cannot reach YouTube. Only `image_search` spot-hits are usable → competitor *visual* claims must be labelled [INFERRED] |
| YouTube comments (audience language) | **NOT AVAILABLE** | no path from this sandbox |
| Google Trends | **NOT AVAILABLE** | off-network |
| yt-dlp / YouTube Data API | **NOT USABLE** | installable (`pip`, `npm`) but the sandbox shell only reaches github/npm/pypi |
| Image generation | **WORKS** | `generate_image`; text in AI images unreliable → all type is added in post |
| Compositing (stroke, shadow, devices, resize, grade) | **WORKS** | ImageMagick 6.9.11 (`convert`/`montage`) |
| Display fonts, open licence (OFL) | **WORKS** | 6 fonts pulled by `fetch_fonts.py` into `ctrforge/fonts/` |
| Vision (judging images by looking) | **WORKS** | `read_file` on any workspace image |
| Google Drive delivery | **WORKS** | Drive connector: `create_file` (folders) + `upload_file` |
| YouTube Studio A/B testing | **USER-SIDE ONLY** | I cannot reach Studio; you run the test and send me results |

**About the attached repository:** this repo is **DeArrow** (`ebhmohammed-max/DeArrow`), a browser
extension that crowdsources *better titles and thumbnails* on YouTube by replacing them with
timestamps. It contains no YouTube API client, no credentials and no scraping toolkit, and it does
not give network access — `ci/invidiouslist.json` is only a list of public Invidious mirrors used by
its own CI. Research access comes from the fetcher paths above, which are verified working.

### Consequence for research method
Because competitor thumbnails can't be downloaded or viewed, competitor *layout/colour/emotion*
observations are my read of category conventions plus whatever `image_search` returns — they are
labelled **[INFERRED]**, never [VERIFIED]. What *is* verifiable at scale is the thing that actually
predicts outliers: which **titles/topics/angles** overperform on which channels, and by how much.
So the research engine here is built around **title + topic + views-per-day + channel-relative
outlier** analysis, which the fetch paths above deliver properly.

## Fonts

`python3 ctrforge/fetch_fonts.py` → pulls OFL display faces from `google/fonts` through
`api.github.com` (the only GitHub host reachable here):

Anton · Archivo Black · Bebas Neue · Russo One · Alfa Slab One · Poppins ExtraBold

All SIL Open Font License — free for commercial YouTube use, no attribution required in the image.

## Usage

```bash
# 1. fonts (once)
python3 ctrforge/fetch_fonts.py

# 2. compose one thumbnail from a spec (base art + type + devices)
python3 ctrforge/forge.py compose ctrforge/out/run/T04.json --out ctrforge/out/run

# 3. QA battery: contact sheet, tiny 160x90 + 120x68, grayscale, blur, mock feed
python3 ctrforge/forge.py qa --out ctrforge/out/run --competitors path/to/competitor_thumbs

# 4. gate the batch
python3 ctrforge/forge.py score ctrforge/out/run/scores.json
```

### Spec format

```json
{
  "name": "T04_Giant_Door",
  "base": "art/t04.png",
  "layers": [
    {"text": "$2,000\nTRAP", "font": "Anton", "size": 13,
     "x": 0.055, "y": 0.10, "anchor": "nw",
     "fill": "#FFE100", "stroke": "#000000", "stroke_px": 0.011,
     "shadow": true, "uppercase": true, "max_w": 0.46, "line_gap": 0.02}
  ],
  "devices": [
    {"type": "circle", "cx": 0.62, "cy": 0.45, "rx": 0.17, "ry": 0.30,
     "color": "#FF2D2D", "width": 0.007}
  ]
}
```

- `size` = **% of output height**; `stroke_px` / device `width` = fraction of height;
  `x`/`y` and device coordinates = fraction of width/height. A spec renders identically at
  2560×1440 and 1280×720.
- `anchor`: two letters, `n`/`c`/`s` for vertical, `w`/`c`/`e` for horizontal (`nw`, `cc`, `se`…).
- `max_w` auto-shrinks the type until it fits that fraction of the width.
- `devices`: `circle`, `box`, `arrow`, `band`.
- Stroke is drawn **behind** the fill (hollow pass + filled pass), so heavy outlines thicken
  letterforms outward instead of eating the glyph. Shadow is an alpha-only blur, so it never
  leaves a grey rectangle on dark art.

Outputs per compose: `masters/[name]_master.jpg` (2560×1440) and `finals/[name].jpg` (1280×720,
stripped, under YouTube's ~2 MB limit — the tool warns if it isn't).

### Score file format

```json
{"thumbnails": [
  {"id": "T01", "name": "Giant Door",
   "scores": {"one_second_clarity": 14, "curiosity_gap": 14, "emotional_pull": 9,
              "relevance_identity": 9, "contrast_hierarchy": 9, "mobile_legibility": 9,
              "concept_proof": 10, "feed_distinctiveness": 9, "channel_fit": 5,
              "credibility_production": 5},
   "promise_payoff": "PASS", "transformation_test": "PASS"}
]}
```

Prints the ranking, flags criteria under 70 % of their maximum, enforces the 85 delivery gate and
the 90 / no-weak-criterion / promise-pass recommendation gate.

## Art-direction lessons learned

- **Never ask the image model for "negative space zones for text".** It draws literal grey panels.
  Ask for a "seamless continuous background" and let the dark areas fall where they fall.
- Generated type is unreliable → generate *art*, add *type* here.
- Check every base plate for panels, borders and half-frames before compositing.

## Layout

```
ctrforge/
  forge.py         compose / qa / score
  fetch_fonts.py   OFL font puller
  fonts/           6 display faces (OFL)
  out/             working output (gitignored)
```
