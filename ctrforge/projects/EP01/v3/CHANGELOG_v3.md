# Batch 01 v3 — Sinhala lettering inside the image, brand-matched

User correction: English-only reads as English content to a Sinhala audience. Rebuild with Sinhala
lettering generated in-image, matching the channel's gold-on-navy banner.

## Findings
- The image model CAN render Sinhala script, at good quality, in metallic gold with outline+shadow.
- It fails on pre-base vowel combinations (ෙ / ො / ේ / ෝ): the kombuwa detaches from its consonant.
  Example caught and rejected: හැදුවේ rendered as හැදුවේ. Also rejected: ඇදගෙන rendered as ඇදුගෙන.
- Mitigation: wording chosen to avoid pre-base vowels where possible; every render zoomed and read
  character-by-character before shipping.

## Shipped (8)
| File | Sinhala on image | Meaning |
|---|---|---|
| T01_gals_ton25 | ගල් ටොන් 25 / මිනිස්සු ඇදගෙන ආවා | 25 tons of stone / people dragged them here |
| T02_pas_yatin | පස් යටින් / සැඟවුණු රහස් | under the soil / hidden secrets |
| T03_kawuda | කවුද? / අභිරහස | who? / mystery |
| T05_walawal_56 | වළවල් 56 / පස් යට | 56 pits / under the soil |
| T06_dura_rataka_gal | දුර රටක ගල් / 700 KM | stones from a far country / 700 km |
| T07_thawama_rahasa | තවම රහස / අවුරුදු 4,500 | still a secret / 4,500 years |
| T08_mini_walak | මිනී වළක් / අවුරුදු 4,500 | a grave / 4,500 years |
| T09_kalendarayak | කැලැන්ඩරයක් / අවුරුද්දට එක දවසයි | a calendar / one day a year |

## Held / pending
- **T04** — rendered ඇදුගෙන instead of ඇදගෙන (stray ු). Not shipped. Regenerate next turn.
- **T10** — no generation left (10/turn cap). Regenerate next turn.
- **T09** — built (316 KB) but blocked by the Drive upload rate limit; uploads next turn.

## Style DNA update (from the user's banner + description)
- Palette: deep navy #0B1A2E, metallic gold #C9A227, cream #EFE6D2.
- Brand promise in the description: evidence separated from speculation — so hooks use question words
  and numbers, never invented claims.
- Lettering: bold Sinhala display, gold fill, thick black outline, soft shadow, left third.
