"""Canvas sizes, backgrounds and element placement for the four images.

Two sizes, each with its own official Liqaat background (used as is, at its own size):
  1200x2000 -> the single-person photos
  1341x2000 -> the group photos
The people keep their original scale (no resizing); only a horizontal shift (dx) is
applied so they fit the canvas. The top of every image stays empty for text.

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
        name="03_man", size="1200x2000", dx=-95,
        elements=[
            ("id_05", 330, 1135, 0.70, 1.0),   # cyan neon cross group
            ("ph_09", 1060, 1000, 0.75, 1.0),  # neon triangle cluster
            ("id_04", 150, 1560, 0.75, 1.0),   # orange stepped cross
        ],
    ),
    dict(
        name="04_woman_tablet", size="1200x2000", dx=0,
        elements=[
            ("id_05", 835, 1110, 0.70, 1.0),
            ("ph_09", 935, 1560, 0.75, 1.0),
            ("id_04", 1095, 1335, 0.65, 1.0),
        ],
    ),
    dict(
        name="01_woman_man_laptop", size="1341x2000", dx=4,
        elements=[
            ("id_05", 200, 1080, 0.75, 1.0),
            ("ph_09", 1200, 990, 0.75, 1.0),
            ("id_04", 130, 1480, 0.70, 1.0),
        ],
    ),
    dict(
        name="02_group_three", size="1341x2000", dx=4,
        elements=[
            ("id_05", 765, 1010, 0.60, 1.0),
            ("ph_09", 140, 1150, 0.70, 1.0),
            ("id_04", 1255, 1000, 0.70, 1.0),
        ],
    ),
]
