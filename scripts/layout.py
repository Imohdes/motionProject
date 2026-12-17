"""Canvas sizes, backgrounds and element placement for the four images.

Two sizes, each with its own official Liqaat background (used as is, at its own size):
  1200x2000 -> the single-person photos
  1341x2000 -> the group photos
The people keep their original scale (no resizing); dx="center" shifts them
horizontally so they sit in the middle of the canvas. The top of every image stays empty for text.

Element sprites are in source/elements, cut from the Liqaat identity PDFs
(id_* from "هوية لقاءات", ph_* and rays_photo from "هوية صورة").
Placement: (sprite, centre x, centre y, scale, opacity).
"""

SIZES = {
    "1200x2000": dict(w=1200, h=2000, background="liqaat_bg_1200x2000.jpg"),
    "1341x2000": dict(w=1341, h=2000, background="liqaat_bg_1341x2000.jpg"),
}

# Light rays from the photo identity, top-left, scaled to the canvas width.
RAYS = ("rays_photo", 1.0)

VARIANTS = [
    dict(
        name="03_man", size="1200x2000", dx="center",
        elements=[
            ("id_05", 215, 1110, 0.70, 1.0),   # cyan neon cross group
            ("ph_09", 990, 1040, 0.75, 1.0),   # neon triangle cluster
            ("id_04", 1040, 1500, 0.75, 1.0),  # orange stepped cross
        ],
    ),
    dict(
        name="04_woman_tablet", size="1200x2000", dx="center",
        elements=[
            ("id_05", 985, 1110, 0.70, 1.0),
            ("ph_09", 215, 1060, 0.75, 1.0),
            ("id_04", 170, 1520, 0.75, 1.0),
        ],
    ),
    dict(
        name="01_woman_man_laptop", size="1341x2000", dx="center",
        elements=[
            ("id_05", 165, 1060, 0.60, 1.0),
            ("ph_09", 1200, 1000, 0.70, 1.0),
            ("id_04", 1250, 1450, 0.65, 1.0),
        ],
    ),
    dict(
        name="02_group_three", size="1341x2000", dx="center",
        elements=[
            ("id_05", 640, 1000, 0.55, 1.0),
            ("ph_09", 150, 1080, 0.65, 1.0),
            ("id_04", 1240, 1060, 0.65, 1.0),
        ],
    ),
]
