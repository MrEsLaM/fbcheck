#!/usr/bin/env bash
# Regenerates the synthetic sample media (no real people, no copyrighted material).
set -e
cd "$(dirname "$0")"
ffmpeg -y -loglevel error -f lavfi -i "testsrc2=size=1080x1920:rate=30:duration=12" \
  -f lavfi -i "sine=frequency=330:duration=12" -af "volume=2dB" \
  -c:v libx264 -crf 40 -preset veryfast -pix_fmt yuv420p -c:a aac -shortest good_reel.mp4
ffmpeg -y -loglevel error -i good_reel.mp4 -i good.srt -c copy -c:s mov_text good_reel_subs.mp4
ffmpeg -y -loglevel error -f lavfi -i "color=c=black:size=480x270:rate=15:duration=2" \
  -f lavfi -i "testsrc2=size=480x270:rate=15:duration=130" -f lavfi -i "sine=frequency=220:duration=132" -af "volume=-45dB" \
  -filter_complex "[0:v][1:v]concat=n=2:v=1:a=0[v]" -map "[v]" -map 2:a -c:v libx264 -crf 40 -preset veryfast -pix_fmt yuv420p -c:a aac bad_video.mp4
python3 - <<'PY'
from PIL import Image, ImageDraw, ImageFilter
import random
random.seed(3)
im = Image.new("RGB", (1080, 1350), (245, 240, 230))
d = ImageDraw.Draw(im)
for i in range(60):
    x, y = random.randint(0, 1000), random.randint(0, 1250)
    d.rectangle([x, y, x + random.randint(30, 200), y + random.randint(30, 200)], fill=tuple(random.randint(0, 255) for _ in range(3)))
im.save("photo_sharp.jpg", quality=92)
im.resize((1080, 1350)).filter(ImageFilter.GaussianBlur(12)).crop((0, 0, 1080, 600)).save("photo_blurry_wide.jpg")
PY
