#!/usr/bin/env python3
"""Монтаж рилса или сторис из сырого дубля одной командой.

  python3 reel.py вход.mp4 выход.mp4 [--music] [--sparkles] [--hook "ТЕКСТ ПЛАШКИ"]

Что делает (правила Марии зашиты внутрь):
  1. Режет только настоящие паузы (тишина > 0,35 с), оставляет по 0,13 с воздуха.
     Начало дубля НЕ режет (там улыбка в камеру), хвост оставляет 0,6 с после последнего слова.
     Разрез, внутри которого громче -38 дБ, отменяется: слова не обрезаются.
  2. Субтитры по словам на матовой плашке эспрессо, активное слово мёдом.
     Плашка ставится автоматически НИЖЕ подбородка по всем кадрам ролика.
  3. Звук: громкость под Инстаграм, тихие концы фраз подтягиваются компрессором.
  4. --music: тихий лаунж под голосом с автоприглушением, затихает до последнего слова.
  5. --sparkles: золотые искры по краям, на лицо и плашку не попадают; салют на слове «подарок».
  6. Рядом кладёт выход_check.jpg: первый кадр, 10 кадров по ролику и последний кадр.
     Проверять глазами ТОЛЬКО этот лист (лицо, плашка, глаза в первом и последнем кадре).
"""
import sys, os, json, math, random, subprocess, argparse, re
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, 'assets/fonts/Oswald-700.ttf')
MUSIC = os.path.join(HERE, 'assets/lounge.mp3')
W, H, FPS = 1080, 1920, 30
IVORY = (250, 244, 232); HONEY = (224, 160, 64)


def sh(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, **kw)


def dur(p):
    return float(sh(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], text=True).stdout)


def words_of(path):
    from faster_whisper import WhisperModel
    raw = sh(['ffmpeg', '-v', 'error', '-i', path, '-f', 's16le', '-ac', '1', '-ar', '16000', '-']).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    m = WhisperModel('medium', compute_type='int8')
    out = []
    for s in m.transcribe(a, language='ru', word_timestamps=True)[0]:
        out += [[w.start, w.end, w.word.strip()] for w in s.words]
    return out


def rms_db(path, a, b):
    r = subprocess.run(['ffmpeg', '-i', path, '-af', f'atrim={a}:{b},astats', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = re.findall(r'RMS level dB: (-?[\d.]+|-inf)', r)
    return float(m[0]) if m and m[0] != '-inf' else -99


def keep_segments(src, W_):
    total = dur(src)
    r = subprocess.run(['ffmpeg', '-i', src, '-af', 'silencedetect=n=-32dB:d=0.35', '-f', 'null', '-'], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', r)]
    en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', r)]
    first, last = W_[0][0], W_[-1][1]
    cuts = []
    for a, b in zip(st, en):
        if a < first or b > last:   # начало и хвост не трогаем тут
            continue
        a2, b2 = a + 0.13, b - 0.13
        if b2 - a2 < 0.15:
            continue
        if rms_db(src, a2, b2) > -38:  # внутри разреза звук, не режем
            continue
        cuts.append((a2, b2))
    if first > 2.0:  # очень длинное начало: оставляем 0,8 с до первого слова
        cuts.insert(0, (0, first - 0.8))
    end = min(total, last + 0.6)
    segs, t = [], 0.0
    for a, b in cuts:
        segs.append((t, a)); t = b
    segs.append((t, end))
    return [(a, b) for a, b in segs if b - a > 0.05]


def remap(t, S):
    acc = 0
    for a, b in S:
        if t <= b:
            return acc + max(t, a) - a
        acc += b - a
    return acc


SMALL = {'и', 'а', 'но', 'в', 'во', 'на', 'по', 'к', 'ко', 'с', 'со', 'у', 'о', 'об', 'от', 'до', 'за', 'из', 'для', 'не', 'ни', 'я', 'ты', 'мы', 'же', 'что', 'как', 'его', 'её', 'их', 'свой', 'твой', 'твои', 'мой'}


def group_words(W_):
    groups, cur = [], []
    for i, w in enumerate(W_):
        cur.append(i)
        gap = W_[i + 1][0] - w[1] if i + 1 < len(W_) else 9
        chars = sum(len(W_[k][2]) for k in cur)
        last_small = w[2].lower().strip('.,!?:;') in SMALL
        if re.search(r'[.!?,:]$', w[2]) or gap > 0.35 or (not last_small and (len(cur) >= 4 or (len(cur) >= 3 and chars > 16))) or len(cur) >= 5:
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    return groups


def face_boxes(path):
    casc = cv2.CascadeClassifier(os.path.join(HERE, 'assets/haarcascade_frontalface_default.xml'))
    cap = cv2.VideoCapture(path); i = 0; boxes = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        if i % 8 == 0:
            g = cv2.cvtColor(cv2.resize(f, (540, 960)), cv2.COLOR_BGR2GRAY)
            for x, y, w, h in casc.detectMultiScale(g, 1.1, 5, minSize=(110, 110)):
                boxes.append((x * 2, y * 2, w * 2, h * 2))
        i += 1
    return boxes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('out')
    ap.add_argument('--music', action='store_true')
    ap.add_argument('--sparkles', action='store_true')
    ap.add_argument('--hook', default='', help='плашка-хук в первые 2,5 с, строки через |')
    ap.add_argument('--fix', default='', help='исправить слова субтитров: "новому=К НОВОМУ;27=2027"')
    A = ap.parse_args()
    work = os.path.splitext(A.out)[0] + '_work'; os.makedirs(work, exist_ok=True)

    W_ = words_of(A.src)
    S = keep_segments(A.src, W_)
    # 1. нарезка + звук
    fc, i = '', 0
    for a, b in S:
        fc += f'[0:v]trim={a}:{b},setpts=PTS-STARTPTS,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}[v{i}];'
        fc += f'[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={max(0, b - a - 0.02):.3f}:d=0.02[a{i}];'
        i += 1
    fc += ''.join(f'[v{k}][a{k}]' for k in range(i)) + f'concat=n={i}:v=1:a=1[v][a];'
    fc += '[a]highpass=f=80,acompressor=threshold=-24dB:ratio=3:attack=10:release=200:makeup=2,loudnorm=I=-14:TP=-1:LRA=9[ao]'
    base = os.path.join(work, 'base.mp4')
    sh(['ffmpeg', '-v', 'error', '-y', '-i', A.src, '-filter_complex', fc, '-map', '[v]', '-map', '[ao]',
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', base])
    D = dur(base)
    starts = [remap(w[0], S) for w in W_]
    words = [w[2].strip('.,!?:;').upper() for w in W_]
    fixes = dict(p.split('=', 1) for p in A.fix.split(';') if '=' in p)
    fixes = {k.strip().upper(): v.strip().upper() for k, v in fixes.items()}
    words = [fixes.get(w, w) for w in words]
    groups = group_words(W_)

    # 2. где лицо: плашку ставим ниже самого низкого подбородка
    boxes = face_boxes(base)
    if boxes:
        chin = max(y + h for x, y, w, h in boxes) + 60   # запас: haar меньше реального лица
        fcx = int(np.median([x + w / 2 for x, y, w, h in boxes]))
        fcy = int(np.median([y + h / 2 for x, y, w, h in boxes]))
        frx = int(np.median([w for x, y, w, h in boxes]) * 0.75)
        fry = int(np.median([h for x, y, w, h in boxes]) * 0.95)
    else:
        chin, fcx, fcy, frx, fry = 1250, 540, 800, 330, 430
    CY = int(min(max(chin + 95, 1300), H - 330))

    dummy = ImageDraw.Draw(Image.new('RGB', (8, 8)))

    def plaque(g, act):
        toks = [words[k] for k in g]; sp = 22; fs = 84
        while True:
            font = ImageFont.truetype(FONT, fs)
            ws = [dummy.textlength(t, font=font) for t in toks]
            if sum(ws) + sp * (len(toks) - 1) + 110 <= 940 or fs < 48:
                break
            fs -= 4
        pw, ph = int(sum(ws) + sp * (len(toks) - 1) + 110), 150
        im = Image.new('RGBA', (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 55
        for k, t, w in zip(g, toks, ws):
            d.text((x, ph / 2), t, font=font, fill=HONEY if k == act else IVORY, anchor='lm'); x += w + sp
        return im

    def in_face(x, y):
        return ((x - fcx) / (frx * 1.25)) ** 2 + ((y - fcy) / (fry * 1.3)) ** 2 < 1 or abs(y - CY) < 120

    random.seed(7)
    P = []
    if A.sparkles:
        while len(P) < 70:
            x, y = random.uniform(0, W), random.uniform(0, H)
            if not in_face(x, y):
                P.append(dict(x=x, y=y, vy=random.uniform(18, 45), vx=random.uniform(-8, 8), r=random.uniform(3, 9),
                              ph=random.uniform(0, 6.28), sp=random.uniform(2, 5), star=random.random() < 0.35))
    gifts = [starts[k] for k, w in enumerate(words) if w.startswith('ПОДАР')]
    burst = [(random.uniform(0, 6.28), random.uniform(250, 650), random.uniform(3, 8)) for _ in range(40)]

    def star(d, x, y, r, a):
        d.polygon([(x, y - r * 3), (x + r * .6, y - r * .6), (x + r * 3, y), (x + r * .6, y + r * .6), (x, y + r * 3),
                   (x - r * .6, y + r * .6), (x - r * 3, y), (x - r * .6, y - r * .6)], fill=(255, 220, 140, a))

    hook_im = None
    if A.hook:
        lines = A.hook.split('|'); hf = ImageFont.truetype(FONT, 96)
        lw = max(dummy.textlength(l, font=hf) for l in lines)
        hook_im = Image.new('RGBA', (int(lw + 120), 70 + 115 * len(lines)), (58, 38, 28, 225))
        hd = ImageDraw.Draw(hook_im)
        for n, l in enumerate(lines):
            hd.text((hook_im.width / 2, 60 + 115 * n + 50), l, font=hf, fill=HONEY if n else IVORY, anchor='mm')
        m = Image.new('L', hook_im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, *hook_im.size), 36, fill=255)
        hook_im.putalpha(m)

    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', base, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    vid = os.path.join(work, 'video.mp4')
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS),
                            '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    cache, f = {}, 0
    while True:
        raw = dec.stdout.read(W * H * 3)
        if len(raw) < W * H * 3:
            break
        fr = np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy(); t = f / FPS; f += 1
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        show = t >= starts[0] - 0.1
        gi = max([k for k, g in enumerate(groups) if starts[g[0]] <= t + 1e-3] or [0])
        g = groups[gi]; act = max([k for k in g if starts[k] <= t + 1e-3] or [g[0]])
        if show:
            if (gi, act) not in cache:
                cache[(gi, act)] = plaque(g, act)
            pim = cache[(gi, act)]
            gt = max(0.0, t - starts[g[0]])
            s = 1.0 + 0.12 * math.exp(-gt * 9) * math.cos(gt * 22) if gt < 0.6 else 1.0
            pw2, ph2 = int(pim.width * s), int(pim.height * s)
            x0, y0 = (W - pw2) // 2, CY - ph2 // 2
            reg = fr[y0:y0 + ph2, x0:x0 + pw2]
            sm = cv2.GaussianBlur(cv2.resize(reg, (max(1, pw2 // 4), max(1, ph2 // 4))), (0, 0), 5)
            frost = cv2.addWeighted(cv2.resize(sm, (pw2, ph2)), 0.45, np.full((ph2, pw2, 3), (28, 38, 58), np.uint8), 0.55, 0)
            mk = Image.new('L', (pw2, ph2), 0); ImageDraw.Draw(mk).rounded_rectangle((0, 0, pw2 - 1, ph2 - 1), int(38 * s), fill=255)
            mk = np.array(mk)[..., None] / 255.0
            reg[:] = (frost * mk + reg * (1 - mk)).astype(np.uint8)
            d.rounded_rectangle((x0, y0, x0 + pw2 - 1, y0 + ph2 - 1), int(38 * s), outline=HONEY + (150,), width=3)
            ov.alpha_composite(pim.resize((pw2, ph2)), (x0, y0))
        if hook_im is not None and t < 2.5:
            al = min(1, t / 0.15, (2.5 - t) / 0.2)
            hi = hook_im.copy(); hi.putalpha(hi.getchannel('A').point(lambda v: int(v * al)))
            ov.alpha_composite(hi, ((W - hi.width) // 2, 260))
        for p in P:
            y = (p['y'] + p['vy'] * t) % H; x = (p['x'] + p['vx'] * t) % W
            if in_face(x, y):
                continue
            a = int(255 * (0.35 + 0.65 * (0.5 + 0.5 * math.sin(p['ph'] + t * p['sp']))))
            if p['star']:
                star(d, x, y, p['r'] * 0.9, a)
            else:
                d.ellipse((x - p['r'] / 2, y - p['r'] / 2, x + p['r'] / 2, y + p['r'] / 2), fill=(255, 226, 150, a))
        if A.sparkles:
            for gt0 in gifts:
                bt = t - gt0
                if 0 <= bt < 1.2:
                    for a_, v, r in burst:
                        x = 540 + math.cos(a_) * v * bt; y = CY + math.sin(a_) * v * bt + 300 * bt * bt
                        if not in_face(x, y):
                            star(d, x, y, r * .8, int(255 * (1 - bt / 1.2)))
        base_im = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)).convert('RGBA')
        base_im.alpha_composite(ov.filter(ImageFilter.GaussianBlur(6))); base_im.alpha_composite(ov)
        enc.stdin.write(cv2.cvtColor(np.array(base_im.convert('RGB')), cv2.COLOR_RGB2BGR).tobytes())
    enc.stdin.close(); enc.wait(); dec.wait()

    # 3. звук: голос + (музыка, затихает до последнего слова)
    last_start = starts[-1]
    if A.music:
        fo = max(0.5, last_start - 0.8)
        af = (f'[2:a]aloop=loop=-1:size=2e9,atrim=0:{D},asetpts=PTS-STARTPTS,volume=0.32,afade=t=in:d=0.3,afade=t=out:st={fo:.2f}:d=0.6[m];'
              f'[1:a]asplit[v1][v2];[m][v2]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=300[md];'
              f'[v1][md]amix=inputs=2:duration=first:normalize=0[a]')
        sh(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', base, '-i', MUSIC, '-filter_complex', af, '-map', '0:v', '-map', '[a]',
            '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', f'{D}', A.out])
    else:
        sh(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', base, '-map', '0:v', '-map', '1:a', '-c', 'copy', A.out])

    # 4. лист проверки
    sh([sys.executable, os.path.join(HERE, 'proverka.py'), A.out])
    print(json.dumps(dict(out=A.out, duration=round(dur(A.out), 2), cut_pauses=len(S) - 1,
                          plaque_center_y=CY, text=' '.join(w[2] for w in W_)), ensure_ascii=False))


if __name__ == '__main__':
    main()
