# لقاءات القصيم 26: شاشات القاعات

Three hall screens (`hall-1.png`, `hall-2.png`, `hall-3.png`, 1125×2000). Each one shows a hall's workshops across the three days. They follow the Tabuk "القاعة (2)" layout and use the Qassim identity: the background, logos, footer, and the sign-language legend and icon.

The data comes from the Qassim day screens for 21, 22 and 23 December 2026. The source screens are in `source/originals/`.

## Regenerate

```bash
cd qassim-halls/source && python3 make_halls.py
```

- The workshop data is in `source/halls.py`, grouped by hall, then by day, then as (title, track, time, sign language).
- The layout and sizes are in `source/make_halls.py` and `source/build.py`. The font is IBM Plex Sans Arabic (OFL), the same face the Qassim screens use.
- `source/assets/bg_clean.png` is the Qassim background with the old tables removed. `source/clean_bg.py` rebuilds it from the three day screens.
