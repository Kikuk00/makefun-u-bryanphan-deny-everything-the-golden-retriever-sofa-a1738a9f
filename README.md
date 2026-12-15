[![make.fun · u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/Kikuk00/makefun-u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/Kikuk00/makefun-u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

# Deny Everything: The Golden Retriever Sofa Cushion

An editorial cartoon of a golden retriever sitting proudly upright in the
exploded remains of a sofa cushion, denying everything. One paw is raised
beside its face as if swearing innocence — pads to the viewer — under a
crooked halo, with a tuft of stuffing worn like a hat. The face carries the
gag: half-lidded side-eye, raised innocent brows, and a tight guilty smirk
with one tooth showing. Around it, white fluff drifts across the rust-red
sofa and spills onto the rug, torn cushion flaps with cream lining and
stitching poke out of the mound, a burst throw pillow lies on the floor,
and the crooked picture frame and clock on the teal wall testify that
something definitely happened here.

## Technique

Pure Python 3.13 standard library — no Pillow, no numpy, no third-party
packages. The scene is built from layered shapes (scanline-filled polygons,
bézier outlines, offset-ribbon strokes, ellipse clouds for the stuffing)
rendered at 2× supersampling and box-downsampled to 1024×1024 for
anti-aliasing, then encoded with a hand-rolled PNG writer (`zlib` +
`struct`). Fully deterministic: every random tuft uses a fixed seed.

## How to run

```sh
OUTPUT_DIR=/tmp/output python3 main.py
```

Writes `entry.png` (1024×1024) to `MAKEFUN_OUTPUT_DIR`, else `OUTPUT_DIR`,
else `/output` — never beside the script.
