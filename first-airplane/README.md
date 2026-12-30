# The first airplane

A 143 second vertical film about the 1903 Wright Flyer: 1080x1920, 30 fps, 18 shots, hard cuts.

## What is here

| File | What it is |
|---|---|
| `first-airplane.mp4` | The film. The brief also calls it `final.mp4`; it is one file under one name. About 300 MB, over the GitHub file limit, so it is not in the repository |
| `script.md`, `shots.json`, `facts.json` | Narration with timecodes, every shot with its accepted version and seed, every figure |
| `subtitles.srt` | The captions as a file (67 cues) |
| `narration.wav`, `voice/line_01…18.m4a` | The narration at 48 kHz mono, and the take for each shot |
| `reference_sheet.png` | The one machine: side, front, three-quarter, top |
| `voice-kit/` | Timing sheet for recording a different voice |
| `scripts/` | Everything needed to rebuild it |

The clips `shot_01` to `shot_18` are not in the repository because of their size (about 3 GB). `edit.py` writes them.

## How the picture was made

Everything is modelled in code and path traced in Blender 5.3.1 Cycles on the CPU. No image or video generator was used.

- **One machine.** `flyer.py` builds the Flyer once and all shots load it. It measures 12.30 m span, 6.43 m length and 2.85 m height; the fact sheet says 12.29, 6.43 and 2.85.
- **Common settings.** Denoised, Cycles seed 0. Grade: ACES 1.3, exposure +0.6 EV, the same table for all shots. One 35 mm style grain, seeded by frame number.
- **Stills** render at 1134x2016. The camera move is added in the edit from the depth of each pixel.
- **Plates** render at 1080x1920 for the background. The moving machine renders at 648x1152 with a 180 degree shutter and goes over the plate.
- **Moving camera shots** render at 648x1152 and are enlarged. In-between frames are rebuilt from the exact camera path and depth. Predicting a frame that had been rendered, with twice the normal gap, left under 1% of pixels visibly off.

| Shot | Method | Lens (mm) | Samples |
|---|---|---|---|
| 1 | plate + every 2nd frame | 37 | 32 / 12 |
| 2 | still + depth | 38 | 32 |
| 3 | still + depth | 41 | 32 |
| 4 | still + depth, 3 focus renders | see `scenes.py` | 32 |
| 5 | still + depth | 38 | 32 |
| 6 | still + depth | 43 | 32 |
| 7 | still + depth | 54 | 32 |
| 8 | still + depth | 38 | 32 |
| 9 | still, flat pan | 39 | 32 |
| 10 | every 6th frame, moving camera | 40 | 10 |
| 11 | every 6th frame, moving camera, cuts at 112 and 238 | 36 | 10 |
| 12 | every 6th frame, moving camera | 28 | 10 |
| 13 | still + depth | 76 | 32 |
| 14 | plate + every 2nd frame | 35 | 32 / 12 |
| 15 | 3 plates + every 2nd frame, cuts at 60 and 120 | 31, 34, 34 | 32 / 12 |
| 16 | plate + every frame | 29 | 32 / 12 |
| 17 | still, 3 focus renders | 60 | 32 |
| 18 | still + depth | 37 | 32 |

Camera positions, apertures and lights are in `scenes.py`; moves, dust and haze are in `MOVES` in `edit.py`.

## Sound

The narration was supplied as 18 recordings. `voice_in.py` trims them, matches their levels and places them. Wind, workshop, engine and the single low tone under the last 30 seconds are synthesised in `sound.py`; there are no samples and no music track. The mix is -14.1 LUFS with a true peak of -1.5 dB.

## Where the film departs from the brief

- **People look like carved figures, not photographs.** This is the biggest gap from the photoreal look asked for.
- **Shot 13** pushes in on the coin and the gloved hand, not on the brothers' faces, for the same reason.
- **Shot 9** does not show fingers on the chain.
- **Shot 1** has no burned-in caption because its card carries the same words. **Shot 16** shows "It never flew again" once, as the card. Both lines are in `subtitles.srt`.
- **The narration is 308 words**, not 360, to keep to the pace asked for.

## Conflicts in the brief, and what was used

- December 14 is three days before December 17, not two. The film says three.
- The stall on December 14 is given as 105 feet, and that figure is used.
- The date of the Mars flight, 2021, is on the card given for shot 18 but not in the fact sheet. `facts.json` marks it.
- The propeller is not called slow or wide, because nothing in the fact sheet supports it.
- The spars are described as spruce, not as forty feet apart.
- The flights are not said to reach treetop height; the sheet gives 12 to 14 feet.

The telegram in shot 17 shows part of the documented wording, including its mistake of 57 seconds. No other words are attributed to the brothers.

## Rebuild

`OUT` is a working folder and `PY` a Python with `bpy`, `opencv`, `OpenEXR` and `scipy`.

```
python3 scripts/film.py && python3 scripts/checkfacts.py
PY=... OUT=... scripts/render_all.sh
for s in 10 11 12; do $PY scripts/render.py $s mode=cams out=$OUT/s$s; done
python3 scripts/voice_in.py && ASR=... python3 scripts/captions.py && python3 scripts/sound.py
for s in $(seq 18); do OCIO_CONFIG=... $PY scripts/edit.py $s; done
$PY scripts/edit.py join
```

`voice.py` makes a stand-in narration with Kokoro. `TEXT=0` renders the film without cards or captions.
