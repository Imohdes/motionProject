# لقاءات القصيم 26: شاشات ورش العمل حسب الأيام

Three day screens. For the display screens use the 4K files `day-21-4k.png`, `day-22-4k.png` and `day-23-4k.png` (2160×3840, portrait). `day-21.png`, `day-22.png` and `day-23.png` are the same screens at the original 1125×2000. They use the layout of the original Qassim day screens: the "ورش العمل" title, the date pill, then the workshops grouped by track, with the columns عنوان الورشة, الوقت and القاعة.

- The workshops come from the hall data in `qassim-halls/source/halls.py`, so the hall edits are included: the new times in Hall 3 on 21 Dec, "كن محترفًا.. وابنِ مسيرتك الوظيفية" (Hall 3, 01:00), and "كفاءة التخصصات التعليمية في سوق العمل" (Hall 2, 02:00). Within a track, rows are sorted by hall and then by time, as on the originals.
- Each day ends with the theater workshops (ورش عمل المسرح). The section heading is "جميع المسارات" and the hall column reads "المسرح":
  - 21 Dec: مستقبل العمل, 01:00–02:00, and قصص ملهمة, 02:00–03:00.
  - 22 Dec: الذكاء العاطفي في زمن التحول الرقمي, 01:00–02:00, and قصص ملهمة, 02:00–03:00.
  - 23 Dec: تأثير الذكاء الاصطناعي في سوق العمل, 01:00–02:00, and قصص ملهمة, 02:00–03:00.
- The track headings are plain, as on the originals. Only the hall screens have coloured track tags.
- The social accounts row (HRDFKSA) is back at the bottom left.
- All text is in SST Arabic at the sizes measured from the originals: title Bold 49.2, date Bold 29.3, track headings Medium 36.4, column headers Bold 24.4, rows Medium 17.5.
- A day now holds 6 sections and 15 or 16 rows, against 5 sections and 12 or 13 on the originals. To fit them without making any text smaller:
  - the title and date sit higher, level with the logo;
  - the header bars are 50 px tall instead of 60;
  - the gaps between sections are smaller;
  - the sign-language legend sits on the footer line.

## Regenerate

Copy the SST Arabic fonts into `qassim-halls/source/fonts/` (they are not in this repo), then run:

```bash
cd qassim-halls/source && python3 make_days.py
```

`make_bg_day.py` builds `assets/bg_day.png`, the background for these screens, from `bg_clean.png`. It moves the legend down and copies the social row back from the original screen.
