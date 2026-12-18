#!/usr/bin/env bash
# Render a composition straight to a looping GIF from lossless frames.
#   scripts/gif.sh <comp?query> <fps> <seconds> <out.gif>
#   e.g. scripts/gif.sh 'countdown?gif=1' 15 7 out/qassim26_countdown_9x16.gif
# Ordered (bayer 1) dithering: identical source pixels stay identical between frames, so only moving parts are re-encoded.
set -euo pipefail
COMP="$1"; FPS="$2"; DUR="$3"; OUT="$4"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
TS=$(python3 -c "import sys; f,d=int(sys.argv[1]),float(sys.argv[2]); print(' '.join(f'{i/f:.3f}' for i in range(round(f*d))))" "$FPS" "$DUR")
node "$(dirname "$0")/stills.mjs" "$COMP" "$TMP" $TS
ffmpeg -v error -y -framerate "$FPS" -pattern_type glob -i "$TMP/*.png" \
  -filter_complex "split[a][b];[a]palettegen=max_colors=256:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=1:diff_mode=rectangle" \
  -loop 0 "$OUT"
ls -la "$OUT"
