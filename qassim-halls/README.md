# لقاءات القصيم 26: شاشات القاعات

Three hall screens. For the display screens use the 4K files `hall-1-4k.png`, `hall-2-4k.png` and `hall-3-4k.png` (2160×3840, portrait). `hall-1.png`, `hall-2.png` and `hall-3.png` are the same screens at the original 1125×2000. Each one shows a hall's workshops across the three days. They follow the Tabuk "القاعة (2)" layout and use the Qassim identity: the background, logos and footer, and the sign-language legend and icon. The social-media accounts row is removed.

- All text is set in **SST Arabic** (Roman, Medium, Bold), the same font as the original screens. The sizes were measured from the originals: title Bold 62, day headings Medium 36.4, column headers Bold 24.4, and rows Medium 17.5.
- Each day heading has its date (21, 22 and 23 December 2026) in the Qassim orange date pill.
- Each track is a coloured tag in the identity colours: الباحثين عن عمل green `#00AB64`, أصحاب العمل navy `#0B4F8A`, رواد الأعمال orange `#DD7B2C`, الموظفين blue `#1691D0`, and الطلاب والطالبات mint `#28D3A1` with navy text. The colours are set in `TRACK_COLORS` in `source/make_halls.py`.
- The workshop-title column is wider than on the Tabuk screen (450 px instead of 340). Every title fits at full size, so none are shrunk.
- The data comes from the Qassim day screens for 21, 22 and 23 December 2026, which are in `source/originals/`.

## Without the track column

`no-track/` holds the same three screens without the المسار column, with the latest data: for example, the sign icon is on «المهارات الشخصية» in Hall 2. Use `no-track/hall-1-4k.png`, `no-track/hall-2-4k.png` and `no-track/hall-3-4k.png` on the display screens; the 1125×2000 files sit next to them. The table keeps the same outer width: the workshop-title column takes the freed space (609 px) and the time column is 226 px.

## Regenerate

SST Arabic is a licensed Monotype font, so it is **not** in this public repo. Copy `SSTArabic-Roman.ttf`, `SSTArabic-Medium.ttf` and `SSTArabic-Bold.ttf` into `source/fonts/`, then run:

```bash
cd qassim-halls/source && python3 make_halls.py
```

For the screens without the track column, run `python3 make_halls.py --no-track`. It writes to `qassim-halls/no-track/`.

- The workshop data is in `source/halls.py`, grouped by hall, then by day, then as (title, track, time, sign language).
- The layout and sizes are in `source/make_halls.py` and `source/build.py`.
- The 4K export renders the text as vector at full resolution. The background is resized once with `source/upscale_bg.py`, which applies gentle sharpening to the logos only.
- `source/assets/bg_clean.png` is the Qassim background with the old tables and the accounts row removed. `source/clean_bg.py` rebuilds it from the three day screens.
