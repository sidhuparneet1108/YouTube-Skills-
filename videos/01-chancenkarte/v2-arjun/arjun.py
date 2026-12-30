"""Video 1, Arjun version: illustrated story explainer timed to the channel owner's own voice.

    python3 arjun.py OUT --voice voice_clean.wav [--workers 4] [--preview SECONDS] [--frames t1,t2,...]

Needs: the cleaned voice track (not in the repo, it's private until published),
timing.json (word timings of that track), assets/ (the illustrations).
Output in OUT: arjun.mp4, arjun.srt, chapters.txt
"""
import argparse
import bisect
import json
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import animate as an                      # noqa: E402  (palette, fonts, music)
from make_video import BG, GOLD, GREEN, MUTED, PANEL, RED, WHITE, font  # noqa: E402

W, H, FPS, SR = 1920, 1080, 30, 48000
serif = an.serif
DARK = (2, 34, 34)
CARD = (10, 70, 66)
CREAM_DIM = (150, 180, 172)
END_HOLD = 12.0
NARR_NOTE = ''

# ---------------------------------------------------------------- words and timing

# Fixes for the speech-to-text output, by word index: spelling of names and German
# words, and a few mishearings. None = drop the word (its time joins the word before).
CORR = {
    10: 'Surprisingly…', 49: 'Meet', 50: 'Arjun.', 66: "He's", 73: 'He', 89: 'His', 95: 'His', 104: 'yet.', 105: 'Oh,',
    112: None, 120: 'Arjun', 123: 'Chancenkarte,', 124: None, 126: 'Opportunity', 127: 'Card.',
    217: 'one:', 228: 'Then', 241: 'Oh', 242: 'well,', 252: 'two,', 264: 'One:', 286: 'Check.', 287: 'Two:',
    290: 'A1', 294: 'B2.', 296: 'A1', 298: 'Check.', 299: 'Hmm.', 300: 'Three:', 310: 'interesting.',
    311: "Let's", 320: 'Pause', 325: 'Age.', 341: 'points.', 342: 'Work', 383: 'or', 391: 'Hmm,',
    393: 'zero.', 405: "Arjun's", 409: 'zero.', 430: 'shortage', 488: 'row', 516: 'Brezel.',
    550: 'Sperrkonto.', 551: None, 580: '1,091', 584: '13,000', 585: None, 630: 'Verpflichtungserklärung,',
    666: 'and', 671: 'experience', 703: 'Card', 718: 'Appointments', 729: 'early.', 730: 'And', 738: 'an',
    762: "authority's,", 781: 'anabin', 798: 'and', 808: None, 900: 'Anyway…', 901: 'Moin!', 902: None,
}
# Extra fixes when the narrator is Emma: where her lines differ from the original recording.
EMMA = {175: None, 362: 'has', 394: 'English.', 395: None, 488: 'row again.', 532: 'for a', 641: "you've",
        642: None, 682: None, 701: 'has an', 874: "you're", 875: None, 884: "you're", 885: None}
MERGE_NEXT = {163, 638, 842}   # "part" + "-time"


def load_words(path, extra=None):
    corr = {**CORR, **(extra or {})}
    raw = json.load(open(path))
    words = []
    for i, (s, e, w) in enumerate(raw):
        w = w.strip()
        if i in corr:
            if corr[i] is None:
                words[-1][2] = e
                continue
            w = corr[i]
        if words and (i - 1) in MERGE_NEXT:
            words[-1][1] += w
            words[-1][2] = e
            continue
        words.append([s, w, e, i])
    return raw, words


def chunks(words):
    """Caption lines: break at sentence ends, at long pauses, or after about 9 words."""
    out, cur = [], []
    for k, w in enumerate(words):
        cur.append(w)
        nxt = words[k + 1] if k + 1 < len(words) else None
        end = w[1][-1] in '.?!…' or (w[1][-1] in ',:' and len(cur) >= 5) or len(cur) >= 9
        if nxt and nxt[0] - w[2] > 0.7:
            end = True
        if end or not nxt:
            out.append(cur)
            cur = []
    res = []
    for k, c in enumerate(out):
        start = c[0][0] - 0.12
        stop = c[-1][2] + 0.35
        if k + 1 < len(out):
            stop = min(stop, out[k + 1][0][0] - 0.12)
        res.append({'start': start, 'end': max(stop, c[-1][2]), 'words': c})
    return res


# ---------------------------------------------------------------- easing and drawing helpers

def clamp(x):
    return max(0.0, min(1.0, x))


def ease(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def back(x, s=1.6):
    x = clamp(x) - 1
    return x * x * ((s + 1) * x + s) + 1


def win(t, t0, t1=None, fin=0.45, fout=0.35):
    """Opacity of something shown from t0 (to t1)."""
    if t0 is None or t < t0:
        return 0.0
    a = ease((t - t0) / fin)
    if t1 is not None:
        a = min(a, 1 - ease((t - t1) / fout))
    return a


ASSET = {}


def asset(name, height=None):
    key = (name, height)
    if key not in ASSET:
        if height is None:
            p = os.path.join(HERE, 'assets', name + ('.jpg' if name[0] == 'B' else '.png'))
            ASSET[key] = Image.open(p).convert('RGBA' if name[0] != 'B' else 'RGB')
        else:
            im = asset(name)
            ASSET[key] = im.resize((round(im.width * height / im.height), height), Image.LANCZOS)
    return ASSET[key]


def fade_img(im, a):
    if a >= 0.99:
        return im
    im = im.copy()
    im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
    return im


def character(frame, name, cx, bottom, height, t, t_in, t_out=None, side='left', bob=True, pop=False):
    a = win(t, t_in, t_out, fin=0.5)
    if a <= 0.01:
        return
    im = asset(name, height)
    p = ease((t - t_in) / 0.55)
    off = {'left': (-(1 - p) * 320, 0), 'right': ((1 - p) * 320, 0), 'bottom': (0, (1 - p) * 260)}[side]
    dy = math.sin((t - t_in) * 2.1) * 6 if bob else 0
    if pop:
        sc = 0.6 + 0.4 * back((t - t_in) / 0.5)
        if sc < 0.995:
            im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BILINEAR)
        off = (0, 0)
    x = int(cx - im.width / 2 + off[0])
    y = int(bottom - im.height + off[1] + dy)
    frame.alpha_composite(fade_img(im, a), (x, y)) if x > -im.width else None


def layer_draw(frame, a, fn, dx=0, dy=0):
    """Draw fn(draw, dx, dy) with opacity a."""
    if a <= 0.01:
        return
    if a >= 0.99:
        fn(ImageDraw.Draw(frame), dx, dy)
        return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    fn(ImageDraw.Draw(lay), dx, dy)
    lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
    frame.alpha_composite(lay)


def card(frame, t, t0, box, title, sub=None, t1=None, accent=GOLD, fill=CARD, tsize=46, ssize=32, num=None):
    a = win(t, t0, t1)
    p = ease((t - t0) / 0.5)

    def fn(d, dx, dy):
        x0, y0, x1, y1 = box
        oy = int((1 - p) * 40)
        d.rounded_rectangle([x0, y0 + oy, x1, y1 + oy], 24, fill=fill)
        d.rounded_rectangle([x0, y0 + oy, x0 + 10, y1 + oy], 5, fill=accent)
        tx = x0 + 44
        if num is not None:
            d.text((x0 + 40, (y0 + y1) / 2 + oy), str(num), font=serif(78), fill=accent, anchor='lm')
            tx = x0 + 120
        if sub:
            d.text((tx, y0 + 26 + oy), title, font=font(tsize), fill=WHITE)
            d.text((tx, y0 + 34 + tsize + oy), sub, font=font(ssize, 'Medium'), fill=CREAM_DIM)
        else:
            d.text((tx, (y0 + y1) / 2 + oy), title, font=font(tsize), fill=WHITE, anchor='lm')
    layer_draw(frame, a, fn)


def text(frame, t, t0, xy, s, f, fill=WHITE, anchor='mm', t1=None, rise=30, popin=False):
    a = win(t, t0, t1)
    if a <= 0.01:
        return
    if popin:
        sc = back((t - t0) / 0.5)
        size = max(4, int(f.size * (0.5 + 0.5 * sc)))
        f = f.font_variant(size=size)
    oy = 0 if popin else int((1 - ease((t - t0) / 0.5)) * rise)
    layer_draw(frame, a, lambda d, dx, dy: d.text((xy[0], xy[1] + oy), s, font=f, fill=fill, anchor=anchor))


def pill(frame, t, t0, cx, cy, s, fill=DARK, color=WHITE, size=34, t1=None):
    a = win(t, t0, t1)
    f = font(size, 'SemiBold')

    def fn(d, dx, dy):
        w = d.textlength(s, font=f)
        d.rounded_rectangle([cx - w / 2 - 34, cy - 36, cx + w / 2 + 34, cy + 36], 36, fill=fill)
        d.text((cx, cy), s, font=f, fill=color, anchor='mm')
    layer_draw(frame, a, fn)


def tick(d, x, y, s, p, fill=GREEN, width=9):
    an.tick(d, x, y, s, clamp(p), fill, width)


# ---------------------------------------------------------------- backgrounds

def bg_image(frame, name, t, t0, t1, dim):
    im = asset(name)
    k = clamp((t - t0) / max(1.0, t1 - t0))
    z = 1.04 + 0.08 * k
    cw, ch = im.width / z, im.height / z
    cx = im.width / 2 + (k - 0.5) * (im.width - cw) * 0.8
    cy = im.height / 2
    box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
    frame.paste(im.resize((W, H), Image.BILINEAR, box=box), (0, 0))
    if dim > 0:
        frame.alpha_composite(STATE['tint'][round(dim * 20)])


def bg_brand(frame, t):
    ox = int(200 + 160 * math.sin(t / 9.0))
    oy = int(150 + 110 * math.cos(t / 11.0))
    frame.paste(STATE['brand'].crop((ox, oy, ox + W, oy + H)), (0, 0))


# ---------------------------------------------------------------- the ten parts

POINTS = [
    ('Qualification partially recognized in Germany', '4'),
    ('Work experience: 5 of the last 7 years', '3'),
    ('Work experience: 2 of the last 5 years', '2'),
    ('German A2 / B1 / B2+', '1 / 2 / 3'),
    ('English C1 or higher', '1'),
    ('Age under 35  /  35 to 40', '2 / 1'),
    ('6+ months in a row legally in Germany (last 5 yrs)', '1'),
    ('Qualification in a shortage occupation', '1'),
    ('Partner also meets the requirements', '1'),
]

PARTS = [  # (first word index, chapter title, source line)
    (0, 'Can you move without a job offer?', None),
    (49, 'Meet Arjun', None),
    (119, 'What the Chancenkarte gives you', 'make-it-in-germany.com'),
    (211, 'Two ways in', 'make-it-in-germany.com'),
    (311, "Counting Arjun's points", 'make-it-in-germany.com'),
    (479, 'The fix: German B1', 'make-it-in-germany.com'),
    (519, 'The money', 'make-it-in-germany.com'),
    (646, 'Documents and applying', 'German Embassy India, Opportunity Card checklist'),
    (730, 'The mistake to avoid', 'anabin.kmk.org'),
    (818, 'Your turn', None),
]


def p1(f, t, T, t0, t1):
    bg_image(f, 'B1', t, t0, t1, 0.45)
    text(f, t, T(1), (W / 2, 300), 'Can you move to Germany', serif(92))
    text(f, t, T(5) + 0.1, (W / 2, 410), 'without a job offer?', serif(92, True), fill=GOLD)
    text(f, t, T(11), (W / 2, 590), 'Yes.', serif(170), fill=WHITE, popin=True)
    pill(f, t, T(19), W / 2, 740, 'But there’s a catch…', fill=RED, color=WHITE, size=40, t1=T(29))
    pill(f, t, T(29), W / 2, 740, 'General information, not legal advice · Official links in the description',
         size=28)
    character(f, 'S4', 1660, 930, 380, t, T(20), side='right')


def p2(f, t, T, t0, t1):
    bg_image(f, 'B1', t, t0, t1, 0.68)
    character(f, 'A1', 430, 940, 780, t, T(49), side='left')
    text(f, t, T(50), (820, 250), 'Arjun', serif(110), anchor='lm')
    pill(f, t, T(51) + 0.2, 1330, 255, 'EXAMPLE · not a real person', fill=GOLD, color=DARK, size=26)
    rows = [(67, '29 years old'), (69, 'Software tester from Pune'), (76, "Bachelor's degree"),
            (78, '3 years of work experience'), (86, 'German: A1 (beginner)')]
    for k, (i, s) in enumerate(rows):
        y = 370 + k * 70

        def fn(d, dx, dy, y=y, s=s):
            d.ellipse([826, y - 9, 844, y + 9], fill=GOLD)
            d.text((870, y), s, font=font(44, 'Medium'), fill=WHITE, anchor='lm')
        layer_draw(f, win(t, T(i)), fn)
    card(f, t, T(89), (820, 735, 1380, 815), 'Dream: a job in Germany', accent=GREEN, tsize=36)
    card(f, t, T(95), (820, 830, 1380, 910), 'Problem: no job offer yet', accent=RED, tsize=36)
    character(f, 'S1', 1680, 930, 300, t, T(109), pop=True)


def p3(f, t, T, t0, t1):
    bg_image(f, 'B2', t, t0, t1, 0.55)
    gone = T(202)
    text(f, t, T(123), (W / 2, 235), 'Chancenkarte', serif(104), t1=gone)
    text(f, t, T(125), (W / 2, 325), 'Germany’s Opportunity Card · a job-search visa', font(38, 'Medium'),
         fill=GOLD, t1=gone)
    cards = [(128, (190, 420, 930, 530), 'Job-search visa'), (139, (990, 420, 1670, 530), 'No job offer needed'),
             (155, (190, 560, 930, 670), 'Valid for up to 1 year'),
             (162, (990, 560, 1670, 670), 'Part-time: up to 20 h/week'),
             (176, (190, 700, 1670, 810), 'Trial work: up to 2 weeks per employer (aimed at a job that fits you)')]
    for i, box, s in cards:
        card(f, t, T(i), box, s, t1=gone, tsize=40)
    character(f, 'S6', 1790, 950, 270, t, T(133), t_out=gone, side='right')
    character(f, 'A1', 640, 940, 700, t, gone + 0.2, side='left')
    text(f, t, T(205), (1000, 430), 'But can he', serif(96), anchor='lm')
    text(f, t, T(205) + 0.25, (1000, 545), 'actually get one?', serif(96, True), fill=GOLD, anchor='lm')


def p4(f, t, T, t0, t1):
    bg_brand(f, t)
    lost = T(243)
    r1 = 1 - 0.6 * ease((t - lost) / 0.5) if t > lost else 1
    hi2 = ease((t - T(251)) / 0.5) if t > T(251) else 0

    def panels(d, dx, dy):
        d.rounded_rectangle([140, 190, 860, 800], 28, fill=PANEL)
        d.rounded_rectangle([960, 190, 1780, 800], 28, fill=PANEL,
                            outline=GOLD if hi2 > 0.5 else None, width=4)
        d.text((190, 230), 'ROUTE 1', font=font(40), fill=GOLD)
        d.text((1010, 230), 'ROUTE 2', font=font(40), fill=GOLD)
    layer_draw(f, win(t, T(211)), panels)

    def route1(d, dx, dy):
        d.text((190, 320), 'Qualification fully', font=font(44, 'Medium'), fill=WHITE)
        d.text((190, 380), 'recognized in Germany', font=font(44, 'Medium'), fill=WHITE)
    layer_draw(f, win(t, T(216)) * r1, route1)
    layer_draw(f, win(t, T(228)) * r1, lambda d, dx, dy: d.text((190, 480), '= skilled worker', font=font(40),
                                                                 fill=GREEN))
    layer_draw(f, win(t, T(234)) * r1, lambda d, dx, dy: d.text((190, 540), 'no points needed', font=font(40),
                                                                 fill=GREEN))
    if t > lost:
        sc = 1.5 - 0.5 * ease((t - lost) / 0.3)
        st = STATE['notarjun']
        im = st.resize((int(st.width * sc), int(st.height * sc)), Image.BILINEAR)
        f.alpha_composite(fade_img(im, ease((t - lost) / 0.2)), (500 - im.width // 2, 680 - im.height // 2))
    layer_draw(f, win(t, T(251)), lambda d, dx, dy: d.text((1240, 238), '(most people)', font=font(32, 'Medium'),
                                                            fill=CREAM_DIM))
    reqs = [(264, 286, 'Degree or 2+ yrs vocational', 'training, recognized where earned'),
            (287, 298, 'German A1  or  English B2', None),
            (300, None, 'At least 6 points', None)]
    for k, (i, ck, s1, s2) in enumerate(reqs):
        y = 330 + k * 150

        def fn(d, dx, dy, y=y, s1=s1, s2=s2, ck=ck, k=k):
            d.text((1010, y), f'{k + 1}.', font=serif(56), fill=GOLD)
            d.text((1080, y + 8), s1, font=font(38, 'Medium'), fill=WHITE)
            if s2:
                d.text((1080, y + 58), s2, font=font(32, 'Medium'), fill=CREAM_DIM)
            if ck and t > T(ck):
                tick(d, 1680, y - 4, 64, (t - T(ck)) / 0.35)
        layer_draw(f, win(t, T(i)), fn)
    if t > T(310):
        pulse = 0.5 + 0.5 * math.sin((t - T(310)) * 6)
        layer_draw(f, 0.4 + 0.6 * pulse, lambda d, dx, dy: d.text((1680, 620), '?', font=serif(90), fill=GOLD))
    character(f, 'S4', 300, 1000, 250, t, T(306), side='bottom')


def p5(f, t, T, t0, t1):
    bg_brand(f, t)
    # which row is lit, what Arjun scores on it
    lit = [(325, 5), (342, 1), (353, 2), (374, 3), (394, 4), (416, 0), (426, 7), (434, 6), (455, 8), (465, None)]
    cur = None
    for i, r in lit:
        if t >= T(i):
            cur = r
    score = {5: (340, '+2', GREEN), 2: (368, '+2', GREEN), 3: (393, '0', RED), 4: (409, '0', RED),
             0: (465, '–', MUTED), 7: (465, '–', MUTED), 6: (465, '–', MUTED), 8: (465, '–', MUTED)}

    def table(d, dx, dy):
        d.text((150, 200), 'How you get points', font=font(30), fill=CREAM_DIM)
        d.text((1010, 200), 'Points', font=font(30), fill=CREAM_DIM)
        d.text((1160, 200), 'Arjun', font=font(30), fill=CREAM_DIM)
        for r, (label, pts) in enumerate(POINTS):
            y = 250 + r * 68
            on = r == cur
            if on:
                d.rounded_rectangle([130, y - 6, 1260, y + 56], 14, fill=(20, 100, 94))
                d.rounded_rectangle([130, y - 6, 140, y + 56], 5, fill=GOLD)
            col = WHITE if on else (200, 215, 205)
            d.text((160, y + 25), label, font=font(34, 'SemiBold' if on else 'Medium'), fill=col, anchor='lm')
            d.text((1010, y + 25), pts, font=font(36), fill=GOLD if on else col, anchor='lm')
            if r in score and t >= T(score[r][0]):
                d.text((1180, y + 25), score[r][1], font=font(40), fill=score[r][2], anchor='mm')
    layer_draw(f, win(t, T(311)), table)
    # counter
    steps = [(0, 0), (340, 2), (371, 4)]
    v0 = 0
    for k, (i, v) in enumerate(steps):
        if t >= T(i):
            v0 = v
    shown = v0
    short = t >= T(471)

    def counter(d, dx, dy):
        d.rounded_rectangle([1330, 200, 1800, 640], 28, fill=PANEL)
        d.text((1565, 255), "Arjun's points", font=font(34), fill=CREAM_DIM, anchor='mm')
        d.text((1565, 400), f'{shown}', font=serif(200), fill=RED if short else GOLD, anchor='mm')
        d.text((1565, 520), 'of 6 needed', font=font(32, 'Medium'), fill=CREAM_DIM, anchor='mm')
        d.rounded_rectangle([1380, 570, 1750, 600], 15, fill=DARK)
        d.rounded_rectangle([1380, 570, 1380 + 370 * min(shown, 6) / 6, 600], 15, fill=RED if short else GOLD)
    layer_draw(f, win(t, T(311)), counter)
    pill(f, t, T(316), 1565, 700, 'Count yours too!', fill=GOLD, color=DARK, size=30, t1=T(342))
    pill(f, t, T(471), 1565, 690, 'Not enough yet', fill=RED, size=32)
    character(f, 'S3', 1600, 1050, 270, t, T(474), pop=True, bob=False)


def p6(f, t, T, t0, t1):
    bg_brand(f, t)
    character(f, 'A5', 450, 930, 560, t, T(479), side='left')
    gone = T(504)

    def german(d, dx, dy):
        d.rounded_rectangle([900, 200, 1780, 410], 28, fill=PANEL)
        d.text((950, 240), 'German', font=font(40), fill=CREAM_DIM)
        flip = t >= T(493)
        d.text((950, 300), 'B1' if flip else 'A1', font=serif(96), fill=GREEN if flip else WHITE)
        if flip:
            d.text((1130, 345), '+2 points', font=font(54), fill=GREEN, anchor='lm')
    layer_draw(f, win(t, T(484), gone), german)
    v = 4 + (2 if t >= T(498) + 0.6 else 0)
    if T(498) <= t < T(501):
        v = 4 + min(2, int((t - T(498)) / max(0.3, T(501) - T(498)) * 3))

    def counter(d, dx, dy):
        d.rounded_rectangle([900, 450, 1780, 690], 28, fill=PANEL)
        d.text((1340, 570), f'{v} / 6', font=serif(150), fill=GREEN if v >= 6 else GOLD, anchor='mm')
    layer_draw(f, win(t, T(484) + 0.3, gone), counter)
    pill(f, t, T(502), 1340, 760, 'Eligible!', fill=GREEN, color=DARK, size=44, t1=gone)
    text(f, t, gone, (1300, 330), 'Learning German isn’t just', serif(70))
    text(f, t, gone + 0.3, (1300, 420), 'about ordering a Brezel.', serif(70))
    text(f, t, T(517), (1300, 560), 'It’s points.', serif(110, True), fill=GOLD, popin=True)
    character(f, 'S5', 1690, 1010, 330, t, T(502), pop=True)
    if T(502) <= t < T(502) + 2.5:
        confetti(f, t - T(502))


def confetti(f, dt):
    d = ImageDraw.Draw(f)
    rng = np.random.default_rng(3)
    for k in range(60):
        x0 = rng.uniform(1450, 1880)
        vx = rng.uniform(-120, 120)
        vy = rng.uniform(-700, -300)
        x = x0 + vx * dt
        y = 820 + vy * dt + 600 * dt * dt
        c = [GOLD, RED, GREEN, WHITE][k % 4]
        a = rng.uniform(0, 6) + dt * 8
        s = 10
        pts = [(x + s * math.cos(a + q), y + s * 0.5 * math.sin(a + q)) for q in (0, 1.6, 3.14, 4.7)]
        if y < 1000:
            d.polygon(pts, fill=c)


def p7(f, t, T, t0, t1):
    bg_image(f, 'B3', t, t0, t1, 0.7)
    gone = T(605)
    card(f, t, T(525), (360, 200, 1560, 300), 'Show you can pay for 1 year of living costs', t1=gone, tsize=44)
    card(f, t, T(546), (360, 330, 1560, 450), 'Blocked account', 'Sperrkonto · pay in up front, take out a fixed '
         'amount each month', t1=gone, tsize=44, ssize=30)
    # money counter
    if t >= T(573):
        p = clamp((t - T(573)) / 1.0)
        val = int(1091 * ease(p))
        text(f, t, T(573), (W / 2, 560), f'€{val:,} a month', serif(120), fill=GOLD, t1=gone)
        text(f, t, T(573) + 0.3, (W / 2, 650), 'official amount for 2026', font(32, 'Medium'), fill=CREAM_DIM, t1=gone)
    text(f, t, T(582), (W / 2, 760), '× 12  =  €13,092 for the year', serif(84), fill=WHITE, t1=gone, popin=True)
    pill(f, t, T(590), W / 2, 862, 'The amount changes · check make-it-in-germany.com', size=28, t1=gone)
    character(f, 'S3', 1720, 1000, 300, t, T(584), t_out=gone, pop=True, bob=False)
    text(f, t, gone, (W / 2, 250), 'Three ways to show the money', serif(72))
    opts = [(gone + 0.2, 'Blocked account', 'Sperrkonto'),
            (T(613), 'Formal letter from someone in Germany', 'Verpflichtungserklärung'),
            (T(631), 'Contract for a part-time job', 'already lined up (max 20 h/week)')]
    for k, (ti, s1, s2) in enumerate(opts):
        y = 340 + k * 165
        card(f, t, ti, (330, y, 1590, y + 140), s1, s2, num=k + 1, tsize=44, ssize=32)


def p8(f, t, T, t0, t1):
    split = T(685)
    if t < split:
        bg_brand(f, t)
    else:
        bg_image(f, 'B4', t, split, t1, 0.62)
    character(f, 'A4', 1560, 950, 720, t, T(646), side='right')
    if t < split + 0.4:
        a = 1 - ease((t - split) / 0.4) if t > split else 1
        items = [(663, 'Passport'), (665, 'Degree + transcripts'), (669, 'German certificate'),
                 (671, 'Experience letters'), (676, 'Proof of funds'), (680, 'CV'), (683, 'Health insurance')]

        def head(d, dx, dy):
            d.text((180, 190), 'Main documents', font=serif(70), fill=WHITE)
            d.text((180, 280), 'Full list: German embassy checklist', font=font(32, 'Medium'), fill=GOLD)
        layer_draw(f, win(t, T(646)) * a, head)
        for k, (i, s) in enumerate(items):
            y = 350 + k * 72

            def fn(d, dx, dy, y=y, s=s, i=i):
                d.rounded_rectangle([180, y, 236, y + 56], 12, outline=GOLD, width=4)
                tick(d, 180, y, 56, (t - T(i) - 0.15) / 0.3, GREEN, 8)
                d.text((270, y + 28), s, font=font(42, 'Medium'), fill=WHITE, anchor='lm')
            layer_draw(f, win(t, T(i)) * a, fn)
    else:
        steps = [(685, 'German embassy or consulate', 'responsible for where you live'),
                 (699, 'Their Opportunity Card page', 'online application + appointment'),
                 (712, 'Fee and waiting times', 'listed on their website'),
                 (718, 'Appointments take time', 'get your documents ready early')]
        for k, (i, s1, s2) in enumerate(steps):
            y = 200 + k * 165
            card(f, t, T(i), (180, y, 1240, y + 140), s1, s2, num=k + 1, tsize=42, ssize=32)


def p9(f, t, T, t0, t1):
    bg_brand(f, t)
    gone = T(784)
    character(f, 'A2', 380, 950, 740, t, T(730), side='left')
    a = win(t, T(739), gone)
    if t > T(752):
        a *= 1 - 0.75 * ease((t - T(752)) / 0.2)

    def bubble(d, dx, dy):
        d.rounded_rectangle([800, 220, 1760, 450], 34, fill=WHITE)
        d.polygon([(860, 450), (900, 450), (830, 510)], fill=WHITE)
        d.text((850, 250), 'Agent', font=font(30), fill=(90, 110, 105))
        d.text((850, 300), '“Pay us, and we', font=serif(60, True), fill=DARK)
        d.text((850, 370), 'guarantee your visa.”', font=serif(60, True), fill=DARK)
    layer_draw(f, a, bubble)
    if T(752) <= t < gone + 0.35:
        p = ease((t - T(752)) / 0.25)
        st = STATE['stamp']
        sc = 1.7 - 0.7 * p
        im = st.resize((int(st.width * sc), int(st.height * sc)), Image.BILINEAR)
        f.alpha_composite(fade_img(im, min(p * 1.5, 1) * (1 - ease((t - gone) / 0.35) if t > gone else 1)),
                          (1280 - im.width // 2, 345 - im.height // 2))
    pill(f, t, T(764), 1280, 600, 'The official checklist is free', fill=GREEN, color=DARK, size=34, t1=gone)
    card(f, t, T(775), (1080, 690, 1780, 800), 'Check your degree:', 'anabin.kmk.org', t1=gone, tsize=36,
         ssize=34)
    character(f, 'S2', 930, 860, 250, t, T(775), t_out=gone, side='bottom')
    text(f, t, gone, (1280, 260), 'Two more mistakes', serif(76))
    card(f, t, T(789), (800, 340, 1780, 500), 'Claiming points without proof', 'every point needs a document',
         accent=RED, tsize=42, ssize=32)
    card(f, t, T(799), (800, 540, 1780, 700), 'Bringing only the minimum money', 'the first month is expensive',
         accent=RED, tsize=42, ssize=32)


def p10(f, t, T, t0, t1):
    bg_image(f, 'B5', t, t0, t1, 0.5 if t < T(858) else 0.7)
    q = T(858)
    character(f, 'A3', 440, 950, 760, t, T(818), side='left')
    items = [(832, '6 points'), (834, 'Up to a year to look for work'), (842, 'Part-time work allowed'),
             (851, 'Money and documents ready')]
    for k, (i, s) in enumerate(items):
        y = 300 + k * 110

        def fn(d, dx, dy, y=y, s=s, i=i):
            d.rounded_rectangle([900, y - 40, 1760, y + 46], 22, fill=CARD)
            tick(d, 925, y - 30, 64, (t - T(i) - 0.1) / 0.3, GREEN, 9)
            d.text((1010, y), s, font=font(44, 'Medium'), fill=WHITE, anchor='lm')
        layer_draw(f, win(t, T(i), q), fn)
    text(f, t, T(861), (1330, 360), 'How many points', serif(92))
    text(f, t, T(861) + 0.2, (1330, 470), 'do you have?', serif(92, True), fill=GOLD)
    pill(f, t, T(867), 1330, 600, 'Tell me in the comments', fill=GOLD, color=DARK, size=40)
    card(f, t, T(888), (900, 690, 1760, 820), 'Next video:', 'the blocked account, step by step', tsize=36,
         ssize=36)


def end_card(f, t, t0):
    bg_brand(f, t)
    ts = t - t0
    hop = ease(ts / 0.6)
    bounce = abs(math.sin(min(ts, 1.3) * math.pi * 2.3)) * 26 * max(0, 1 - ts / 1.3)
    sl = asset('S1', 210)
    f.alpha_composite(sl, (int(520 - (1 - hop) * 500), int(50 + (1 - hop) * 40 - bounce)))
    layer_draw(f, ease((ts - 0.35) / 0.5), lambda d, dx, dy: an.brand_title(d, 790, 100, 110))
    d = ImageDraw.Draw(f)
    d.rounded_rectangle([180, 300, 1060, 795], 26, outline=MUTED, width=3)
    d.text((220, 320), 'Watch next', font=font(40), fill=WHITE)
    d.ellipse([1300, 380, 1640, 720], outline=MUTED, width=3)
    d.text((1470, 760), 'Subscribe', font=font(40), fill=WHITE, anchor='mt')
    for k, ln in enumerate(['Arjun is an example. General information, not legal advice. Sources in the description.',
                            'Not affiliated with the German government or any embassy.' + NARR_NOTE]):
        d.text((W / 2, 900 + k * 44), ln, font=font(30, 'Medium'), fill=MUTED, anchor='mt')


DRAW = [p1, p2, p3, p4, p5, p6, p7, p8, p9, p10]

# ---------------------------------------------------------------- frame

STATE = {}


def init_worker(raw, words, caps, parts, total, end_t):
    STATE.update(raw=raw, words=words, caps=caps, parts=parts, total=total, end_t=end_t)
    STATE['cap_starts'] = [c['start'] for c in caps]
    brand = Image.new('RGB', (W + 400, H + 300), BG)
    d = ImageDraw.Draw(brand)
    for (cx, cy, r, c) in [(400, 300, 420, (10, 80, 76)), (1900, 900, 480, (40, 62, 50)),
                           (1500, 200, 300, (30, 74, 66)), (700, 1150, 380, (2, 46, 50))]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)
    brand = brand.filter(ImageFilter.GaussianBlur(160))
    grain = np.random.default_rng(7).normal(0, 4, (brand.height, brand.width, 1))
    STATE['brand'] = Image.fromarray(np.clip(np.asarray(brand, np.float32) + grain, 0, 255).astype(np.uint8))
    # tint overlays for photos, plus a soft dark band under the header and captions
    grad = np.zeros((H, 1), np.float32)
    yy = np.arange(H)
    grad[:, 0] = np.clip((yy - 820) / 260, 0, 1) * 0.55 + np.clip((170 - yy) / 170, 0, 1) * 0.45
    STATE['tint'] = []
    for k in range(21):
        a = np.clip(k / 20 + grad * (1 - k / 20), 0, 1)
        arr = np.zeros((H, W, 4), np.uint8)
        arr[..., :3] = BG
        arr[..., 3] = (np.repeat(a, W, axis=1) * 255).astype(np.uint8)
        STATE['tint'].append(Image.fromarray(arr, 'RGBA'))
    STATE['stamp'] = make_stamp('NOBODY CAN', 'GUARANTEE A VISA', RED, 620)
    STATE['notarjun'] = make_stamp('NOT', 'ARJUN', RED, 300)


def make_stamp(l1, l2, col, w):
    h = int(w * 0.5)
    im = Image.new('RGBA', (w + 40, h + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 20, w + 20, h + 20], 18, outline=col, width=max(6, w // 60))
    d.text((w / 2 + 20, h * 0.38 + 20), l1, font=font(int(h * 0.26), 'Black'), fill=col, anchor='mm')
    d.text((w / 2 + 20, h * 0.72 + 20), l2, font=font(int(h * 0.22), 'Black'), fill=col, anchor='mm')
    # ink texture
    noise = np.random.default_rng(1).random((im.height, im.width)) > 0.18
    a = np.asarray(im.getchannel('A')) * noise
    im.putalpha(Image.fromarray(a.astype(np.uint8)))
    return im.rotate(-8, resample=Image.BICUBIC, expand=True)


def T(i):
    return STATE['raw'][i][0]


def caption(frame, cap, t):
    d = ImageDraw.Draw(frame)
    f = font(42, 'SemiBold')
    ws = cap['words']
    line = ' '.join(w[1] for w in ws)
    tw = d.textlength(line, font=f)
    if tw > W - 360:
        f = font(36, 'SemiBold')
        tw = d.textlength(line, font=f)
    top = H - 150
    d.rounded_rectangle([W / 2 - tw / 2 - 40, top, W / 2 + tw / 2 + 40, top + 84], 22, fill=DARK)
    x = W / 2 - tw / 2
    for s, w, e, _ in ws:
        col = WHITE if t >= e else (GOLD if t >= s else (150, 180, 172))
        d.text((x, top + 42), w, font=f, fill=col, anchor='lm')
        x += d.textlength(w + ' ', font=f)


def render(t):
    parts, end_t = STATE['parts'], STATE['end_t']
    frame = Image.new('RGBA', (W, H), BG + (255,))
    if t >= end_t:
        end_card(frame, t, end_t)
        return frame.convert('RGB')
    k = max(0, bisect.bisect_right([p['t0'] for p in parts], t) - 1)
    p = parts[k]
    DRAW[k](frame, t, T, p['t0'], p['t1'])
    # header
    d = ImageDraw.Draw(frame)
    frame.alpha_composite(an.seal(84), (70, 34))
    a = ease((t - p['t0']) / 0.6)
    layer_draw(frame, 1, lambda dd, dx, dy: an.brand_title(dd, 160, 34, 30))
    layer_draw(frame, a, lambda dd, dx, dy: dd.text((160 - (1 - a) * 60, 70), p['title'], font=serif(48),
                                                     fill=WHITE))
    tw = d.textlength(p['title'], font=serif(48))
    d.rounded_rectangle([160, 136, 160 + tw * a, 142], 3, fill=RED)
    pos = f'{k + 1} / {len(parts)}'
    d.text((W - 80, 56), pos, font=font(28), fill=MUTED, anchor='ra')
    if p['src']:
        d.text((W - 80, 96), f'Source: {p["src"]} · checked Dec 2026', font=font(24, 'Medium'), fill=MUTED,
               anchor='ra')
    # flash in at each new part
    if k > 0 and t - p['t0'] < 0.3:
        fl = Image.new('RGBA', (W, H), BG + (int(255 * (1 - (t - p['t0']) / 0.3)),))
        frame.alpha_composite(fl)
    # captions
    ci = bisect.bisect_right(STATE['cap_starts'], t) - 1
    if ci >= 0 and t < STATE['caps'][ci]['end']:
        caption(frame, STATE['caps'][ci], t)
    # progress bar
    total = STATE['total']
    d.rectangle([0, H - 8, W, H], fill=(2, 40, 40))
    d.rectangle([0, H - 8, int(W * t / total), H], fill=GOLD)
    for q in parts[1:]:
        x = int(W * q['t0'] / total)
        d.rectangle([x - 1, H - 8, x + 1, H], fill=BG)
    return frame.convert('RGB')


def render_range(job):
    f0, f1, path = job
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '21',
                          '-tune', 'animation', '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
    for fr in range(f0, f1):
        p.stdin.write(render(fr / FPS).tobytes())
    p.stdin.close()
    assert p.wait() == 0
    return path


# ---------------------------------------------------------------- sound effects (generated here)

def sfx_track(total, events):
    n = int(total * SR)
    out = np.zeros(n, np.float32)
    rng = np.random.default_rng(5)
    for t0, kind in events:
        i0 = int(t0 * SR)
        if kind == 'pop':
            L = int(0.12 * SR)
            tt = np.arange(L) / SR
            y = np.sin(2 * np.pi * (500 + 2500 * tt) * tt) * np.exp(-tt * 35) * 0.35
        elif kind == 'ding':
            L = int(0.6 * SR)
            tt = np.arange(L) / SR
            y = (np.sin(2 * np.pi * 1318.5 * tt) + 0.4 * np.sin(2 * np.pi * 2637 * tt)) * np.exp(-tt * 7) * 0.18
        elif kind == 'thump':
            L = int(0.3 * SR)
            tt = np.arange(L) / SR
            y = (np.sin(2 * np.pi * 70 * tt) * np.exp(-tt * 14) * 0.7
                 + rng.standard_normal(L) * np.exp(-tt * 40) * 0.12)
        elif kind == 'sparkle':
            L = int(0.8 * SR)
            tt = np.arange(L) / SR
            y = np.zeros(L)
            for k in range(6):
                s = int(k * 0.09 * SR)
                f0 = 1800 + k * 260
                seg = np.sin(2 * np.pi * f0 * tt[:L - s]) * np.exp(-tt[:L - s] * 12) * 0.09
                y[s:] += seg
        else:
            continue
        j = min(n, i0 + len(y))
        out[i0:j] += y[:j - i0].astype(np.float32)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--voice', required=True)
    ap.add_argument('--workers', type=int, default=os.cpu_count() or 2)
    ap.add_argument('--preview', type=float)
    ap.add_argument('--narrator', choices=['owner', 'emma'], default='owner',
                    help='emma: use timing-emma.json and the Emma caption fixes')
    ap.add_argument('--frames', help='comma-separated times: save stills only')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    emma = args.narrator == 'emma'
    global NARR_NOTE
    NARR_NOTE = ' Narration: AI voice.' if emma else ''
    raw, words = load_words(os.path.join(HERE, 'timing-emma.json' if emma else 'timing.json'), EMMA if emma else None)
    caps = chunks(words)
    import soundfile as sf
    voice, vsr = sf.read(args.voice)
    assert vsr == SR
    end_t = raw[900][0] - 0.15
    total = max(len(voice) / SR, end_t) + END_HOLD - (len(voice) / SR - end_t) * 0
    total = end_t + END_HOLD
    parts = []
    for k, (i, title, src) in enumerate(PARTS):
        t0 = 0.0 if k == 0 else raw[i][0] - 0.25
        parts.append({'t0': t0, 'title': title, 'src': src})
    for k in range(len(parts)):
        parts[k]['t1'] = parts[k + 1]['t0'] if k + 1 < len(parts) else end_t
    if args.frames:
        init_worker(raw, words, caps, parts, total, end_t)
        for ts in args.frames.split(','):
            render(float(ts)).save(os.path.join(args.out, f'f_{float(ts):07.2f}.png'))
        return
    # chapters and captions
    with open(os.path.join(args.out, 'chapters.txt'), 'w') as fh:
        for p in parts:
            s = int(round(p['t0']))
            fh.write(f'{s // 60}:{s % 60:02d} {p["title"]}\n')
    srt = []
    for c in caps:
        srt.append(f'{len(srt) + 1}\n{an.stamp(c["start"] + 0.12)} --> {an.stamp(c["end"])}\n'
                   + ' '.join(w[1] for w in c['words']) + '\n')
    open(os.path.join(args.out, 'arjun.srt'), 'w').write('\n'.join(srt))
    # audio: voice, music bed (ducked under the voice), sound effects
    vtrack = np.zeros(int(total * SR), np.float32)
    vtrack[:min(len(voice), len(vtrack))] = voice[:len(vtrack)]
    sf.write(os.path.join(args.out, 'voice.wav'), vtrack, SR)
    bed, _ = an.music_bed(total, [p['t0'] for p in parts] + [end_t])
    sf.write(os.path.join(args.out, 'bed.wav'), bed, SR)
    Tt = lambda i: raw[i][0]  # noqa: E731
    ev = [(Tt(i), 'pop') for i in (20, 49, 109, 133, 306, 474, 479, 584, 646, 730, 775, 818)]
    ev += [(Tt(i), 'ding') for i in (340, 371, 493, 832, 834, 842, 851, 663, 665, 669, 671, 676, 680, 683)]
    ev += [(Tt(i), 'thump') for i in (243, 752)]
    ev += [(Tt(502), 'sparkle'), (end_t + 0.35, 'sparkle')]
    sf.write(os.path.join(args.out, 'sfx.wav'), sfx_track(total, ev), SR)
    length = min(total, args.preview) if args.preview else total
    nframes = int(math.ceil(length * FPS))
    nparts = args.workers * 3
    bounds = [nframes * j // nparts for j in range(nparts + 1)]
    jobs = [(bounds[j], bounds[j + 1], os.path.join(args.out, f'part{j:02d}.mp4')) for j in range(nparts)]
    with Pool(args.workers, initializer=init_worker, initargs=(raw, words, caps, parts, total, end_t)) as pool:
        files = pool.map(render_range, jobs)
    lst = os.path.join(args.out, 'parts.txt')
    open(lst, 'w').write(''.join(f"file '{os.path.abspath(f)}'\n" for f in files))
    mp4 = os.path.join(args.out, 'arjun.mp4')
    flt = ('[1:a]aresample=48000,asplit=2[v1][v2];'
           '[2:a][v1]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=400[m];'
           '[v2][m][3:a]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[a]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst,
                    '-i', os.path.join(args.out, 'voice.wav'), '-i', os.path.join(args.out, 'bed.wav'),
                    '-i', os.path.join(args.out, 'sfx.wav'),
                    '-filter_complex', flt, '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac',
                    '-b:a', '192k', '-ar', '48000', '-t', f'{length:.3f}', '-movflags', '+faststart', mp4],
                   check=True)
    for fl in files:
        os.remove(fl)
    print(f'{nframes} frames, {length:.1f} s -> {mp4}')
    print(open(os.path.join(args.out, 'chapters.txt')).read())


if __name__ == '__main__':
    main()
