# لقاءات القصيم 26: شاشات القاعات

Three hall screens (`hall-1.png`, `hall-2.png`, `hall-3.png`, 1125×2000). Each one shows a hall's workshops across the three days. They follow the Tabuk "القاعة (2)" layout and use the Qassim identity: the background, logos and footer, and the sign-language legend and icon. The social-media accounts row is removed.

- All text is set in **SST Arabic** (Roman, Medium, Bold), the same font as the original screens. The sizes were measured from the originals: title Bold 62, day headings Medium 36.4, column headers Bold 24.4, and rows Medium 17.5.
- The workshop-title column is wider than on the Tabuk screen (450 px instead of 340). Every title fits at full size, so none are shrunk.
- The data comes from the Qassim day screens for 21, 22 and 23 December 2026, which are in `source/originals/`.

## Regenerate

SST Arabic is a licensed Monotype font, so it is **not** in this public repo. Copy `SSTArabic-Roman.ttf`, `SSTArabic-Medium.ttf` and `SSTArabic-Bold.ttf` into `source/fonts/`, then run:

```bash
cd qassim-halls/source && python3 make_halls.py
```

- The workshop data is in `source/halls.py`, grouped by hall, then by day, then as (title, track, time, sign language).
- The layout and sizes are in `source/make_halls.py` and `source/build.py`.
- `source/assets/bg_clean.png` is the Qassim background with the old tables and the accounts row removed. `source/clean_bg.py` rebuilds it from the three day screens.
