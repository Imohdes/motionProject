# motionProject

## Liqaat Al-Qassim 26: people photos in the event identity

Four images, two at each size, each on its official Liqaat background used as is:

| Size | Background | Images |
|---|---|---|
| 1200×2000 | `source/background/liqaat_bg_1200x2000.jpg` | `03_man`, `04_woman_tablet` |
| 1341×2000 | `source/background/liqaat_bg_1341x2000.jpg` | `01_woman_man_laptop`, `02_group_three` |

- The people are the same as in `source/people/`: no resizing and no recolouring, centred horizontally, at the same height on the canvas. They only fade out at the bottom, where the old ribbons covered them.
- The top of every image stays empty for text.
- The graphic elements come from the identity PDFs ("هوية لقاءات" and "هوية صورة"): the neon cross, the triangle cluster, the stepped cross and the light rays. Photos and landmarks from the PDFs are not used. The elements cut from the PDFs are in `source/elements/`.

### Output (`output/<size>/`)

- `*_liqaat_<size>.png` / `.jpg`: the final image
- `*_liqaat_<size>_layers.psd`: editable layers (Background, Light rays, Elements, People, Haze)
- `layers/<name>/`: the same layers as PNGs

### Rebuild

```bash
pip install -r requirements.txt
python scripts/build.py            # element positions: scripts/layout.py
```

`scripts/make_masks.py` recreates the person masks. `scripts/pdf_strip_background.py` removes the background from an identity PDF, so its elements can be rendered on their own with `pdftocairo -transp`.

## Floating-island scenes (`output/scenes/<size>/`)

Scenes in the style of the island references, on the same two Liqaat backgrounds,
with the sky removed so the top of each image is free for text:

| Size | With people | Without people |
|------|-------------|----------------|
| 1200x2000 | `construction_worker`, `training` | |
| 1341x2000 | `skyline_woman` | `hr_phone` |

- `source/scenes/<name>.jpg`: the scene image. `construction_worker` and `skyline_woman` are
  the references as is; `academy` (a training academy island with a graduation cap and a signpost) is only
  used by the programmes poster and is built when named.
- `training` is built by `scripts/build_training_group.py`: three photos (the welding
  trainer with a trainee, a man in a wheelchair with his phone, a woman opening her car's
  door) cut out unchanged, laid out with depth and relit as one cinematic photograph (orange
  rim light from the left, teal and green from the right, haze, a light glossy floor,
  welding sparks, a few training panels, towers far behind out of focus); the room fades
  into the background around them while the people stay whole. The car's badge and
  lettering are painted out.
- `hr_phone` (in place of the metro scene) is built by `scripts/build_hr_phone.py`: a
  floating 3D phone in chrome and warm gold showing the Hadaf page of the Fund's website
  (`source/scenes/hr_phone_screen.png`, put on the screen in its perspective, behind the cards
  in front of it), cards around it (a rising chart, a checklist, a five-star candidate card)
  and HR icons on the round buttons (handshake, team, ID badge, organisation chart, star,
  briefcase, target, calendar, checklist); a warm glow behind it, a faded reflection under it.
- `source/scenes/<name>_erase.png` (optional): parts removed from the scene, treated as sky.
- `source/scenes/<name>_sky.png`: sky mask (SAM). The build refines it with closed-form
  matting, keys out the old gradient under the island, and adds a soft mist.
- Each scene has a final PNG + JPG, a layered PSD (background, elements, scene, mist) and the
  same layers as PNGs in `layers/<name>/`.

```bash
python scripts/build_scenes.py            # all island scenes
python scripts/build_scenes.py skyline    # one
python scripts/build_training_group.py    # the training group
python scripts/build_hr_phone.py          # the HR phone
```

## Double-exposure portrait

`python scripts/build_double_exposure.py` → `output/scenes/1200x2000/career_journey_liqaat_1200x2000.*`
(PNG, JPG, layered PSD and PNG layers). The man from the construction scene, chest up, without
the hard hat, his head and the soft natural light on it from the first version; inside him, in
our warm miniature style, three layers: a simple training room with two desks, a trainer and
one trainee as soft silhouettes and charts on the screen (training), a construction site with
a welder in a hard hat seen only as a silhouette (guidance), a modern office (empowerment); the
Riyadh skyline behind
him; neon identity elements around him; no text.

## Posters (جناح الصندوق)

Four pavilion posters at the scene sizes (1341×2000 and 1200×2000), built from HTML/CSS layers and rendered with Chromium:

```bash
python scripts/poster_assets.py          # scene cut-outs, hands island, 3D icons -> build/posters/assets
python scripts/build_posters.py          # -> output/posters/*.png / *.jpg
python scripts/build_posters.py --layers # also one transparent PNG per layer group (for PSD)
```

| Poster | Size | Visual |
|---|---|---|
| services | 1341×2000 | hands holding the metro island, services orbiting it |
| journey | 1200×2000 | the career-journey island (university, training centre, towers), a light trail from the compass companion through glass orbs: يُرشد / ويُدرب / ويمكّن |
| programmes | 1200×2000 | the training academy, 8 glass programme cards with 3D icons |
| steps | 1341×2000 | the woman, floating stepping stones up to the compass |

White line icons (training, empowerment, guidance) as SVG and 1024px transparent PNG:
`python scripts/make_icons.py` → `output/icons/`.

Programme icons in the same style, one per programme (empowerment, on-the-job training,
e-learning, job-search allowance, income support, training support, career guidance, job
accommodation: the job seeker and the employer in two overlapping circles, a check where
they meet), as SVG and 1024px transparent PNG in `output/icons/programmes/`, with a
preview of all eight with their names: `python scripts/make_programme_icons.py`.

Headlines mix SST Arabic Bold and Light, the rest of the text is Bold, list items are Roman.
The SST fonts are licensed: put them in `source/fonts/` locally (they are git-ignored).
