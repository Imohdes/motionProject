# motionProject

## Liqaat Al-Qassim 26 – people photos in the event identity

The four people photos in `source/people/` rebuilt in the **Liqaat Al-Qassim 26** identity
(references in `reference/`). The people are kept exactly as they are (same faces, same
size, same position), and the empty space at the top of each photo stays empty for text.
Only the background and the elements change:

- the brand gradient: blue, green and orange, with a mint glow behind the people
- the diagonal light rays
- the cyan neon Najdi cross, the orange stepped cross and the green, blue and orange neon triangles
- faint stepped outlines, a glass cross and a soft haze where the bodies fade out at the bottom

### Output (`output/`)

| File | What it is |
|---|---|
| `*_liqaat.png` / `*_liqaat.jpg` | final image, 1333×2000 (same size as the original) |
| `*_liqaat_layers.psd` | editable layers: Background, People, Haze, Front elements |
| `layers/<name>/` | the same layers as separate PNGs |

### Rebuild

```bash
pip install -r requirements.txt
python scripts/make_masks.py   # only if source/masks is missing (BiRefNet + matting)
python scripts/build.py        # or: python scripts/build.py 03
```

Element positions for each photo are in `VARIANTS` in `scripts/liqaat_svg.py`.
The SVG layers are rendered with Chromium through Playwright (`scripts/render_svg.js`).
