#!/usr/bin/env python3
"""Лист проверки ролика: одна картинка вместо десятков кадров.

  python3 proverka.py ролик.mp4  ->  ролик_check.jpg

Верхний ряд: ПЕРВЫЙ кадр и ПОСЛЕДНИЙ кадр крупно (глаза открыты? лицо не кривое?).
Ниже 10 кадров по всему ролику с отметкой секунды (плашка не на лице? ничего не висит вне своего момента?).
Плюс в подписи: длительность и громкость (норма около -14 LUFS).
"""
import sys, os, re, subprocess
from PIL import Image, ImageDraw, ImageFont

src = sys.argv[1]
out = os.path.splitext(src)[0] + '_check.jpg'
D = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src],
                         capture_output=True, text=True).stdout)


def frame(t, w):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{max(0, t):.2f}', '-i', src, '-frames:v', '1',
                          '-vf', f'scale={w}:-2', '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True).stdout
    from io import BytesIO
    return Image.open(BytesIO(raw)).convert('RGB')


big = [frame(0, 300), frame(D - 0.08, 300)]
ts = [D * (k + 0.5) / 10 for k in range(10)]
small = [frame(t, 150) for t in ts]
bh, sh_ = big[0].height, small[0].height
sheet = Image.new('RGB', (1500, bh + 2 * sh_ + 90), (30, 24, 20))
d = ImageDraw.Draw(sheet)
f = ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets/fonts/Oswald-700.ttf'), 22)
sheet.paste(big[0], (0, 30)); sheet.paste(big[1], (310, 30))
d.text((5, 8), 'ПЕРВЫЙ КАДР', fill=(255, 210, 120), font=f); d.text((315, 8), 'ПОСЛЕДНИЙ КАДР', fill=(255, 210, 120), font=f)
for k, (t, im) in enumerate(zip(ts, small)):
    x = 630 + (k % 5) * 172 if k < 5 else 630 + (k - 5) * 172
    y = 30 if k < 5 else 30 + sh_ + 30
    sheet.paste(im, (x, y)); d.text((x + 4, y + 4), f'{t:.1f}s', fill=(255, 60, 60), font=f)
r = subprocess.run(['ffmpeg', '-i', src, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
lufs = re.findall(r'I:\s+(-?[\d.]+) LUFS', r)
d.text((5, sheet.height - 40), f'Длительность {D:.1f} с   Громкость {lufs[-1] if lufs else "?"} LUFS', fill=(240, 240, 240), font=f)
sheet = sheet.crop((0, 0, 1500, max(30 + bh, 30 + 2 * sh_ + 30) + 50))
sheet.save(out, quality=80)
print(out)
