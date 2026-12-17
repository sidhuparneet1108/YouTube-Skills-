"""Animated, voiced version of video 1.

Uses the script (SECTIONS), graphics style and voice from make_video.py and adds:
motion (slide-ins, a moving highlight bar, count-ups, drawn ticks), a drifting
background, word-by-word captions, a progress bar, on-screen sources, an end
card, and a music bed and whooshes generated here (nothing licensed, nothing
to be claimed).

    python3 animate.py out --voice af_heart --speed 0.92 --models <folder with Kokoro model files>

Output in out/: chancenkarte.mp4, chancenkarte.srt, voice.wav, bed.wav
"""
import argparse
import bisect
import hashlib
import math
import os
import subprocess
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import make_video as mv
from make_video import BG, GOLD, GREEN, H, MUTED, PANEL, POINTS, RED, SECTIONS, W, WHITE, chunks, font, wrap

FPS = 30
SR = 24000
DIM = (74, 128, 120)
HILITE = (20, 100, 94)
HERE = os.path.dirname(os.path.abspath(__file__))
SIGN_OFF = 'Anyway, Moin!'


def serif(size, italic=False):
    name = 'DMSerifDisplay-Italic.ttf' if italic else 'DMSerifDisplay-Regular.ttf'
    return ImageFont.truetype(os.path.join(HERE, 'fonts', name), size)


_SEAL = {}


def seal(height):
    """The channel mascot (cut out of the logo), scaled to a height in pixels."""
    if height not in _SEAL:
        im = Image.open(os.path.join(HERE, 'seal.png'))
        _SEAL[height] = im.resize((round(im.width * height / im.height), height), Image.LANCZOS)
    return _SEAL[height]


def brand_title(d, x, y, size, anchor='l'):
    """'Anyway, Moin!' with Moin! in red italics. anchor 'l' = left edge at x, 'm' = centred on x."""
    f1, f2 = serif(size), serif(size, italic=True)
    w1 = d.textlength('Anyway, ', font=f1)
    w = w1 + d.textlength('Moin!', font=f2)
    x0 = x - w / 2 if anchor == 'm' else x
    d.text((x0, y), 'Anyway, ', font=f1, fill=WHITE)
    d.text((x0 + w1, y), 'Moin!', font=f2, fill=RED)
    return w
CHECKED = 'checked Dec 2026'
SECTION_LEAD = 0.5      # seconds of motion before the voice starts in a new section
STEP_GAP = 0.35
SECTION_PAUSE = 0.6
END_CARD = 10.0         # room for YouTube end-screen elements

SOURCES = {
    'What is the Chancenkarte?': 'make-it-in-germany.com',
    'Who can apply?': 'make-it-in-germany.com',
    'The points table': 'make-it-in-germany.com',
    "Example: let's count": 'make-it-in-germany.com',
    'Proof of funds': 'make-it-in-germany.com',
    'Documents': 'German Embassy India, Opportunity Card checklist',
    'How to apply': 'German Embassy India',
    'Common mistakes': 'anabin.kmk.org, German Embassy India',
}


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def group(scene, a, dx, dy, fn):
    """Draw fn(draw, ox, oy) onto scene with opacity a and offset (dx, dy)."""
    if a <= 0.01:
        return
    dx, dy = int(dx), int(dy)
    if a >= 0.99:
        fn(ImageDraw.Draw(scene), dx, dy)
        return
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    fn(ImageDraw.Draw(layer), dx, dy)
    layer.putalpha(layer.getchannel('A').point(lambda v: int(v * a)))
    scene.alpha_composite(layer)


def tick(d, x, y, s, p, fill, width=7):
    """A check mark in a box at (x, y) of size s, drawn up to fraction p."""
    pts = [(x + s * 0.22, y + s * 0.52), (x + s * 0.44, y + s * 0.74), (x + s * 0.8, y + s * 0.2)]
    l1 = math.dist(pts[0], pts[1])
    l2 = math.dist(pts[1], pts[2])
    want = (l1 + l2) * p
    if want <= l1:
        f = want / l1
        d.line([pts[0], (lerp(pts[0][0], pts[1][0], f), lerp(pts[0][1], pts[1][1], f))], fill=fill, width=width)
    else:
        f = (want - l1) / l2
        d.line([pts[0], pts[1], (lerp(pts[1][0], pts[2][0], f), lerp(pts[1][1], pts[2][1], f))],
               fill=fill, width=width, joint='curve')


def cross(d, x, y, s, fill, width=8):
    d.line([(x, y), (x + s, y + s)], fill=fill, width=width)
    d.line([(x + s, y), (x, y + s)], fill=fill, width=width)


# ---------------------------------------------------------------- visuals
# Each takes (scene, state, prev_state, a, ts): a = eased progress of this
# step's entrance, ts = seconds since the step started.


def v_big(scene, lines, prev, a, ts):
    sizes = [110, 64, 56]
    y = 300 if len(lines) > 1 else 360
    d0 = ImageDraw.Draw(scene)
    for i, s in enumerate(lines):
        f = serif(sizes[0] + 10) if i == 0 else font(sizes[min(i, 2)])
        ai = ease((ts - 0.14 * i) / 0.5)
        tw = d0.textlength(s, font=f)

        def draw(d, ox, oy, s=s, f=f, y=y, i=i, tw=tw):
            d.text(((W - tw) / 2 + ox, y + oy), s, font=f, fill=GOLD if i == 0 else WHITE)
        group(scene, ai, 0, (1 - ai) * 50, draw)
        bottom = y + d0.textbbox((0, 0), s, font=f)[3]
        if i == 0:
            bar = ease((ts - 0.3) / 0.5) * tw * 0.5
            if bar > 2:
                d0.rounded_rectangle([W / 2 - bar / 2, bottom + 22, W / 2 + bar / 2, bottom + 30], 4, fill=RED)
            y = bottom + 70
        else:
            y += sizes[min(i, 2)] + 40


def v_list(scene, state, prev, a, ts):
    if state == 'DISCLAIMER':
        def draw(d, ox, oy):
            d.rounded_rectangle([260, 230 + oy, W - 260, 680 + oy], 26, fill=PANEL)
            d.rounded_rectangle([260, 230 + oy, 274, 680 + oy], 7, fill=GOLD)
            for y, s, f, c in [(290, 'General information', font(64), GOLD),
                               (400, 'Not legal or visa advice', font(48, 'Medium'), WHITE),
                               (480, 'Official links: in the description', font(48, 'Medium'), WHITE),
                               (560, 'Rules can change', font(48, 'Medium'), MUTED)]:
                d.text(((W - d.textlength(s, font=f)) / 2, y + oy), s, font=f, fill=c)
        aa = 1 if prev == 'DISCLAIMER' else a
        group(scene, aa, 0, (1 - aa) * 40, draw)
        return
    items, cur = state
    prev_n = len(prev[0]) if isinstance(prev, tuple) else 0
    y0 = 200
    for i, s in enumerate(items):
        on = i == cur
        y = y0 + i * 110
        new = i >= prev_n
        ai = ease((ts - 0.15 * (i - prev_n)) / 0.45) if new else 1

        def draw(d, ox, oy, s=s, on=on, y=y):
            d.rounded_rectangle([200 + ox, y, W - 200 + ox, y + 92], 22, fill=HILITE if on else PANEL)
            if on:
                d.rounded_rectangle([200 + ox, y, 212 + ox, y + 92], 6, fill=GOLD)
            d.ellipse([235 + ox, y + 28, 271 + ox, y + 64], fill=GOLD if on else MUTED)
            d.text((300 + ox, y + 20), s, font=font(46, 'Bold' if on else 'Medium'), fill=WHITE if on else MUTED)
        group(scene, ai, (1 - ai) * 120, 0, draw)


def v_facts(scene, k, prev, a, ts):
    cards = [('Job-search visa', 'No job offer needed'), ('Up to 1 year', 'Look for work in Germany'),
             ('20 hours / week', 'Part-time work allowed'), ('Up to 2 weeks', 'Trial work, per employer')]
    cw, ch = 760, 250
    for i, (t1, t2) in enumerate(cards):
        x = 160 + (i % 2) * (cw + 80)
        y = 190 + (i // 2) * (ch + 50)

        def card(d, ox, oy, x=x, y=y, t1=t1, t2=t2, lit=False, cur=False):
            d.rounded_rectangle([x, y + oy, x + cw, y + ch + oy], 26, fill=HILITE if cur else PANEL)
            if lit:
                d.rounded_rectangle([x, y + oy, x + 14, y + ch + oy], 7, fill=GOLD)
            d.text((x + 50, y + 60 + oy), t1, font=font(64), fill=GOLD if cur else (WHITE if lit else DIM))
            d.text((x + 50, y + 150 + oy), t2, font=font(38, 'Medium'), fill=WHITE if lit else DIM)
        group(scene, 1, 0, 0, card)
        if i < k:
            group(scene, 1, 0, 0, lambda d, ox, oy, card=card: card(d, ox, oy, lit=True))
        elif i == k:
            ai = 1 if prev == k else a
            group(scene, ai, 0, 0, lambda d, ox, oy, card=card: card(d, ox, oy, lit=True, cur=True))


def v_routes(scene, k, prev, a, ts):
    def fade_for(need):
        if k < need:
            return 0
        return 1 if (need < k or prev == k) else a

    d = ImageDraw.Draw(scene)
    d.rounded_rectangle([160, 190, 860, 720], 26, fill=PANEL)
    d.rounded_rectangle([940, 190, 1760, 720], 26, fill=PANEL)
    r1 = ['Qualification', 'fully recognized', 'in Germany', '', '= No points needed']
    rows = [(3, 'Degree / 2-yr vocational'), (3, '(recognized where earned)'),
            (4, 'German A1  or  English B2'), (5, 'Min. 6 points')]

    def r1_dim(dd, ox, oy):
        dd.text((210, 230), 'ROUTE 1', font=font(40), fill=DIM)
        for i, s in enumerate(r1):
            dd.text((210, 320 + i * 70), s, font=font(46, 'Medium'), fill=DIM)
    group(scene, 1 - fade_for(1), 0, 0, r1_dim)
    group(scene, 1 - fade_for(2), 0, 0, lambda dd, ox, oy: dd.text((990, 230), 'ROUTE 2  (most people)',
                                                                   font=font(40), fill=DIM))
    for i, (need, s) in enumerate(rows):
        group(scene, 1 - fade_for(need), 0, 0, lambda dd, ox, oy, s=s, i=i: dd.text(
            (990, 320 + i * 90), s, font=font(46, 'Medium'), fill=DIM))

    def r1_draw(dd, ox, oy):
        dd.text((210 + ox, 230), 'ROUTE 1', font=font(40), fill=GOLD if k == 1 else WHITE)
        for i, s in enumerate(r1):
            dd.text((210 + ox, 320 + i * 70), s, font=font(46, 'Medium'), fill=WHITE)
    f1 = fade_for(1)
    group(scene, f1, 0, 0, r1_draw)
    f2 = fade_for(2)
    group(scene, f2, 0, 0, lambda dd, ox, oy: dd.text((990, 230), 'ROUTE 2  (most people)', font=font(40),
                                                       fill=GOLD))
    for i, (need, s) in enumerate(rows):
        fr = fade_for(need)

        def row(dd, ox, oy, s=s, i=i, need=need):
            dd.text((990 + ox, 320 + i * 90), s, font=font(46, 'Bold' if need == k else 'Medium'),
                    fill=GOLD if need == k else WHITE)
        group(scene, fr, 0, 0, row)


def v_table(scene, k, prev, a, ts):
    d = ImageDraw.Draw(scene)
    y0 = 210
    d.text((200, 160), 'How you get them', font=font(30), fill=MUTED)
    d.text((1560, 160), 'Points', font=font(30), fill=MUTED)

    def ry(i):
        return y0 + i * 64

    if k >= 0:
        frm = ry(prev) if isinstance(prev, int) and prev >= 0 else ry(k)
        y = lerp(frm, ry(k), a)
        bar_a = a if not (isinstance(prev, int) and prev >= 0) else 1
        group(scene, bar_a, 0, 0, lambda dd, ox, oy: dd.rounded_rectangle([170, y - 6, W - 170, y + 58], 14,
                                                                          fill=(70, 58, 12)))
        group(scene, 1, 0, 0, lambda dd, ox, oy: dd.rounded_rectangle([170, y - 6, 182, y + 58], 6, fill=GOLD))
    for i, (s, p) in enumerate(POINTS):
        bright = k < 0
        ai = (1 if prev == k else a) if i == k else 0

        def base_row(dd, ox, oy, s=s, p=p, i=i, bright=bright):
            dd.text((200, ry(i)), s, font=font(38, 'Medium'), fill=WHITE if bright else MUTED)
            dd.text((1560, ry(i)), p, font=font(40), fill=GOLD if bright else MUTED)
        group(scene, 1 - ai, 0, 0, base_row)
        if i == k:

            def row(dd, ox, oy, s=s, p=p, i=i):
                dd.text((200 + ox, ry(i)), s, font=font(38, 'Bold'), fill=WHITE)
                dd.text((1560, ry(i)), p, font=font(44), fill=GOLD)
            group(scene, ai, 0, 0, row)
    d.text((200, ry(len(POINTS)) + 10), 'Minimum: 6 points', font=font(44), fill=GREEN)


def v_calc(scene, k, prev, a, ts):
    d = ImageDraw.Draw(scene)
    d.rounded_rectangle([260, 180, W - 260, 800], 26, fill=PANEL)
    d.text((320, 220), "Bachelor's  ·  29 years old  ·  3 years IT  ·  German B1", font=font(42), fill=WHITE)
    rows = [('Under 35', '+2', GOLD), ('2+ years experience (last 5 years)', '+2', GOLD)]
    y = 330
    for i, (label, val, col) in enumerate(rows):
        need = i + 1
        ai = 0 if k < need else (a if (k == need and prev != k) else 1)
        group(scene, 1 - ai, 0, 0, lambda dd, ox, oy, label=label, y=y: dd.text(
            (320, y), label, font=font(46, 'Medium'), fill=DIM))
        if k >= need:

            def row(dd, ox, oy, label=label, val=val, y=y):
                dd.text((320 + ox, y), label, font=font(46, 'Medium'), fill=WHITE)
                dd.text((1480 + ox, y), val, font=font(50), fill=GOLD)
            group(scene, ai, (1 - ai) * 60, 0, row)
        y += 90
    # third row: German B1 (+2), switching to A1 (+0) at k >= 4
    b1_a = 0 if k < 3 else (a if (k == 3 and prev != 3) else 1)
    group(scene, 1 - b1_a, 0, 0, lambda dd, ox, oy, yy=y: dd.text((320, yy), 'German B1', font=font(46, 'Medium'),
                                                                   fill=DIM))
    a1_a = 0 if k < 4 else (a if (k == 4 and prev != 4) else 1)

    def b1(dd, ox, oy, yy=y):
        dd.text((320 + ox, yy), 'German B1', font=font(46, 'Medium'), fill=WHITE)
        dd.text((1480 + ox, yy), '+2', font=font(50), fill=GOLD)

    def a1(dd, ox, oy, yy=y):
        dd.rectangle([300, yy - 10, 1600, yy + 64], fill=PANEL)
        dd.text((320, yy + oy), 'German A1 only', font=font(46, 'Bold'), fill=WHITE)
        dd.text((1480, yy + oy), '+0', font=font(50), fill=RED)
    group(scene, b1_a, (1 - b1_a) * 80, 0, b1)
    group(scene, a1_a, 0, (1 - a1_a) * 20, a1)
    y += 90
    d.line([320, y, W - 320, y], fill=MUTED, width=3)
    if k >= 3:
        if k == 3:
            val = lerp(0, 6, a) if prev != 3 else 6
        elif k == 4:
            val = lerp(6, 4, a) if prev != 4 else 4
        else:
            val = 4
        n = int(round(val))
        ok = k == 3 and n >= 6
        d.text((320, y + 30), 'Total', font=font(56), fill=WHITE)
        d.text((1400, y + 26), f'{n}', font=font(64), fill=GREEN if ok else (WHITE if n > 4 else RED))
        mark_a = a if (k in (3, 4) and prev != k) else 1
        if ok:
            group(scene, ease((mark_a - 0.6) / 0.4), 0, 0,
                  lambda dd, ox, oy: tick(dd, 1470, y + 34, 56, 1, GREEN, 9))
        elif k >= 4 and mark_a > 0.6:
            cross(d, 1480, y + 44, 40, RED, 9)
    if k >= 5:
        ai = a if prev != 5 else 1

        def banner(dd, ox, oy):
            dd.rounded_rectangle([420, 860 + oy - 40, W - 420, 940 + oy - 40], 20, fill=GOLD)
            s = 'Learn German: B1 = +2 points'
            f = font(46)
            dd.text(((W - dd.textlength(s, font=f)) / 2, 873 + oy - 40), s, font=f, fill=BG)
        group(scene, ai, 0, (1 - ai) * 60, banner)


def v_checklist(scene, k, prev, a, ts):
    docs = ['Official embassy checklist', 'Passport', 'Degree + transcripts', 'Recognition document',
            'Language certificate', 'Experience letters', 'Proof of funds', 'CV', 'Health insurance']
    kp = prev if isinstance(prev, int) else -1
    d = ImageDraw.Draw(scene)
    order = 0
    for i, s in enumerate(docs):
        col, row = i // 5, i % 5
        x, y = 200 + col * 800, 190 + row * 105
        ticked = (i > 0 and i <= k) or (i == 0 and k >= 9)
        was = (i > 0 and i <= kp) or (i == 0 and kp >= 9)
        on = i <= k
        d.rounded_rectangle([x, y + 8, x + 52, y + 60], 10, outline=GOLD if on else MUTED, width=4)
        ai = 0 if not on else (1 if i <= kp else ease((ts - 0.1 * order) / 0.4))
        group(scene, 1 - ai, 0, 0, lambda dd, ox, oy, s=s, x=x, y=y: dd.text((x + 80, y + 6), s,
                                                                            font=font(46, 'Medium'), fill=MUTED))
        if on:
            group(scene, ai, 0, 0, lambda dd, ox, oy, s=s, x=x, y=y: dd.text((x + 80, y + 6), s, font=font(46),
                                                                             fill=WHITE))
        if ticked:
            p = 1 if was else ease((ts - 0.1 * order) / 0.45)
            tick(d, x, y + 8, 52, p, GOLD)
        if (on and i > kp) or (ticked and not was):
            order += 1
    if k >= 9:
        ai = 1 if kp >= 9 else a
        group(scene, ai, 0, (1 - ai) * 30, lambda dd, ox, oy: dd.text((200, 730 + oy), 'Full checklist: link in '
                                                                      'the description', font=font(40), fill=GOLD))


def v_mistakes(scene, k, prev, a, ts):
    items = [('Counting points without proof', 'Every point needs a document'),
             ('Not checking degree recognition', 'Check it on anabin.kmk.org'),
             ('Bringing only the minimum money', 'The first month is expensive'),
             ('Trusting agents blindly', 'Nobody can guarantee you a visa')]
    for i, (t1, t2) in enumerate(items):
        y = 180 + i * 150

        def card(dd, ox, oy, y=y, t1=t1, t2=t2, i=i, state='dim'):
            fill = {'dim': PANEL, 'seen': PANEL, 'cur': HILITE}[state]
            dd.rounded_rectangle([200 + ox, y, W - 200 + ox, y + 135], 22, fill=fill)
            c1 = DIM if state == 'dim' else WHITE
            dd.text((240 + ox, y + 22), f'{i + 1}', font=font(76), fill=DIM if state == 'dim' else RED)
            dd.text((340 + ox, y + 18), t1, font=font(48, 'Bold' if state == 'cur' else 'Medium'), fill=c1)
            dd.text((340 + ox, y + 80), t2, font=font(34, 'Medium'),
                    fill=GOLD if state == 'cur' else (MUTED if state == 'seen' else DIM))
        ai = (1 if prev == k else a) if i == k else 0
        if i < k:
            group(scene, 1, 0, 0, lambda dd, ox, oy, card=card: card(dd, ox, oy, state='seen'))
        else:
            group(scene, 1 - ai, 0, 0, card)
        if i == k:
            group(scene, ai, -(1 - ai) * 100, 0, lambda dd, ox, oy, card=card: card(dd, ox, oy, state='cur'))


def v_summary(scene, k, prev, a, ts):
    rows = [('1 year', 'in Germany to find a job, no offer needed'), ('6 points', '+ language + proof of funds'),
            ('Step 1', 'Count your points')]
    for i, (t1, t2) in enumerate(rows):
        y = 230 + i * 170
        if i > k:
            continue
        ai = a if (i == k and prev != k) else 1

        def row(dd, ox, oy, y=y, t1=t1, t2=t2, i=i):
            dd.text((260 + ox, y), t1, font=font(84), fill=GOLD)
            dd.text((720 + ox, y + 24), t2, font=font(50, 'Medium'), fill=WHITE)
        group(scene, ai, -(1 - ai) * 120, 0, row)


def v_end(scene, state, prev, a, ts):
    d = ImageDraw.Draw(scene)
    # the seal hops in and the sign-off pops up beside it
    hop = ease(ts / 0.6)
    bounce = abs(math.sin(min(ts, 1.3) * math.pi * 2.3)) * 26 * max(0, 1 - ts / 1.3)
    sl = seal(190)
    scene.alpha_composite(sl, (int(560 - (1 - hop) * 500), int(60 + (1 - hop) * 40 - bounce)))
    p = ease((ts - 0.35) / 0.5)
    if p > 0.01:
        group(scene, p, 0, (1 - p) * 30, lambda dd, ox, oy: brand_title(dd, 790 + ox, 110 + oy, 104))
    # Areas for YouTube end-screen elements (add them in Studio: video left, subscribe right).
    d.rounded_rectangle([180, 300, 1060, 795], 26, outline=MUTED, width=3)
    d.text((220, 320), 'Watch next', font=font(40), fill=WHITE)
    d.ellipse([1300, 380, 1640, 720], outline=MUTED, width=3)
    d.text((1355, 740), 'Subscribe', font=font(40), fill=WHITE)
    lines = ['Not affiliated with the German government or any embassy.',
             'General information, not legal advice. Sources in the description.',
             'Voiceover: AI text-to-speech.']
    for i, ln in enumerate(lines):
        f2 = font(30, 'Medium')
        d.text(((W - d.textlength(ln, font=f2)) / 2, 880 + i * 44), ln, font=f2, fill=MUTED)


VISUALS = {'big': v_big, 'list': v_list, 'facts': v_facts, 'routes': v_routes, 'table': v_table,
           'calc': v_calc, 'checklist': v_checklist, 'mistakes': v_mistakes, 'summary': v_summary, 'end': v_end}

# ---------------------------------------------------------------- timeline


def tts(voice, text, cache):
    key = hashlib.sha1(f'{voice.voice}|{voice.speed}|{text}'.encode()).hexdigest()[:16]
    path = os.path.join(cache, key + '.npy')
    if os.path.exists(path):
        return np.load(path)
    audio, sr = voice.say(text)
    assert sr == SR, sr
    np.save(path, audio)
    return audio


def build(voice, cache):
    """Return steps (with caption pieces and word timings), section starts, voice track, total length."""
    steps, sections, track = [], [], []
    t = 0.0
    for si, (name, kind, stps) in enumerate(SECTIONS):
        sections.append((t, name))
        prev = None
        for k, (spoken, state) in enumerate(stps):
            lead = (0.25 if si == 0 else SECTION_LEAD) if k == 0 else 0
            audio = tts(voice, spoken, cache)
            alen = len(audio) / SR
            gap = STEP_GAP + (SECTION_PAUSE if k == len(stps) - 1 else 0)
            track += [np.zeros(int(round(lead * SR)), np.float32), audio.astype(np.float32),
                      np.zeros(int(round(gap * SR)), np.float32)]
            start, vstart = t, t + lead
            pieces = chunks(spoken)
            weights = [len(p) for p in pieces]
            pcs, pt = [], vstart
            for pi, p in enumerate(pieces):
                vd = alen * weights[pi] / sum(weights)
                end = pt + vd + (gap if pi == len(pieces) - 1 else 0)
                if pi == 0:
                    pstart = start
                else:
                    pstart = pt
                pcs.append({'text': p, 'start': pstart, 'vstart': pt, 'vdur': vd, 'end': end})
                pt += vd
            dur = lead + alen + gap
            steps.append({'si': si, 'name': name, 'kind': kind, 'state': state, 'prev': prev, 'k': k,
                          'start': start, 'end': start + dur, 'sec_start': sections[-1][0], 'pieces': pcs})
            prev = state
            t += dur
    sections.append((t, 'End'))
    bye = tts(voice, SIGN_OFF, cache)
    bye_at = 0.6
    blen = len(bye) / SR
    steps.append({'si': len(SECTIONS), 'name': 'Thanks for watching', 'kind': 'end', 'state': None, 'prev': None,
                  'k': 0, 'start': t, 'end': t + END_CARD, 'sec_start': t,
                  'pieces': [{'text': SIGN_OFF, 'start': t + bye_at, 'vstart': t + bye_at, 'vdur': blen,
                              'end': t + bye_at + blen, 'hidden': True}]})
    end = np.zeros(int(round(END_CARD * SR)), np.float32)
    i0 = int(bye_at * SR)
    end[i0:i0 + len(bye)] = bye[:len(end) - i0]
    track.append(end)
    t += END_CARD
    return steps, sections, np.concatenate(track), t


# ---------------------------------------------------------------- music and effects (generated here)

def music_bed(total, section_starts):
    sr = 48000
    n = int(total * sr)
    t = np.arange(n) / sr
    out = np.zeros(n, np.float32)
    # Am - F - C - G, 4 seconds each, soft pad of sines with a slow swell.
    chords = [[110.0, 130.81, 164.81, 220.0], [87.31, 130.81, 174.61, 220.0],
              [130.81, 164.81, 196.0, 261.63], [98.0, 146.83, 196.0, 246.94]]
    clen = 4.0
    for ci in range(int(total / clen) + 2):
        c = chords[ci % 4]
        s0 = int(max(0, (ci * clen - 0.6)) * sr)
        s1 = min(n, int((ci * clen + clen + 0.6) * sr))
        if s0 >= n:
            break
        tt = t[s0:s1]
        local = tt - (ci * clen - 0.6)
        env = np.sin(np.pi * np.clip(local / (clen + 1.2), 0, 1)) ** 2
        seg = np.zeros_like(tt)
        for f in c:
            for det, amp in ((0, 1.0), (0.35, 0.5), (-0.35, 0.5)):
                seg += amp * np.sin(2 * np.pi * (f + det) * tt)
            seg += 0.15 * np.sin(2 * np.pi * 2 * f * tt)
        out[s0:s1] += (seg * env).astype(np.float32)
        # soft plucks on chord tones, one per beat (120 bpm), an octave up
        for b in range(8):
            bt = ci * clen + b * 0.5
            p0 = int(bt * sr)
            if p0 >= n:
                break
            p1 = min(n, p0 + int(0.9 * sr))
            pt = np.arange(p1 - p0) / sr
            f = c[[0, 2, 1, 3, 2, 1, 3, 2][b]] * 2
            out[p0:p1] += (0.9 * np.sin(2 * np.pi * f * pt) * np.exp(-pt * 5.5)).astype(np.float32)
    out /= np.max(np.abs(out)) + 1e-9
    out *= 0.06   # about 20 dB under the voice
    # whoosh at each new section: filtered noise sweep
    rng = np.random.default_rng(7)
    for st in section_starts[1:]:
        w0 = int(st * sr)
        wl = int(0.45 * sr)
        if w0 + wl > n:
            continue
        noise = rng.standard_normal(wl).astype(np.float32)
        y = np.zeros(wl, np.float32)
        acc = 0.0
        for i in range(wl):
            alpha = 0.02 + 0.25 * (i / wl)
            acc += alpha * (noise[i] - acc)
            y[i] = acc
        env = np.sin(np.pi * np.arange(wl) / wl) ** 2
        out[w0:w0 + wl] += 0.12 * y * env / (np.max(np.abs(y)) + 1e-9)
    # fade in and out
    fl = int(1.5 * sr)
    out[:fl] *= np.linspace(0, 1, fl)
    out[-int(3 * sr):] *= np.linspace(1, 0, int(3 * sr))
    return out, sr


# ---------------------------------------------------------------- rendering

STATE = {}


def init_worker(steps, sections, total):
    bg = Image.new('RGB', (W + 400, H + 300), BG)
    d = ImageDraw.Draw(bg)
    for (cx, cy, r, c) in [(400, 300, 420, (10, 80, 76)), (1900, 900, 480, (40, 62, 50)),
                           (1500, 200, 300, (30, 74, 66)), (700, 1150, 380, (2, 46, 50))]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)
    bg = bg.filter(ImageFilter.GaussianBlur(160))
    grain = np.random.default_rng(7).normal(0, 5, (bg.height, bg.width, 1))
    bg = Image.fromarray(np.clip(np.asarray(bg, np.float32) + grain, 0, 255).astype(np.uint8))
    STATE['bg'] = bg
    STATE['steps'], STATE['sections'], STATE['total'] = steps, sections, total
    STATE['starts'] = [s['start'] for s in steps]
    STATE['cache'] = {}
    STATE['caps'] = {}


def caption(frame, piece, t):
    d = ImageDraw.Draw(frame)
    key = piece['text']
    f = font(42, 'SemiBold')
    if key not in STATE['caps']:
        lines = wrap(d, key, f, W - 360)
        lh = 56
        top = H - 60 - lh * len(lines) - 30
        words = []
        for li, ln in enumerate(lines):
            x = (W - d.textlength(ln, font=f)) / 2
            for w in ln.split(' '):
                words.append((w, x, top + 18 + li * lh))
                x += d.textlength(w + ' ', font=f)
        STATE['caps'][key] = (top, words)
    top, words = STATE['caps'][key]
    d.rounded_rectangle([140, top, W - 140, H - 50], 22, fill=(2, 34, 34))
    total_chars = sum(len(w) + 1 for w, _, _ in words)
    frac = (t - piece['vstart']) / max(piece['vdur'], 0.01)
    spoken = frac * total_chars
    acc = 0
    for w, x, y in words:
        acc += len(w) + 1
        if acc <= spoken:
            col = WHITE
        elif acc - (len(w) + 1) <= spoken:
            col = GOLD
        else:
            col = (150, 180, 172)
        d.text((x, y), w, font=f, fill=col)


def render(t):
    steps, starts = STATE['steps'], STATE['starts']
    i = max(0, bisect.bisect_right(starts, t) - 1)
    st = steps[i]
    ts = t - st['start']
    tsec = t - st['sec_start']
    a = ease(ts / 0.55)
    a_sec = ease(tsec / 0.6)
    ox = 200 + 160 * math.sin(t / 9.0)
    oy = 150 + 110 * math.cos(t / 11.0)
    frame = STATE['bg'].crop((int(ox), int(oy), int(ox) + W, int(oy) + H)).convert('RGBA')
    d = ImageDraw.Draw(frame)
    # brand mark (top left) and section header; the end card has its own big sign-off instead
    name = st['name']
    hdr = 0 if st['kind'] == 'end' else a_sec
    if hdr:
        frame.alpha_composite(seal(84), (70, 34))

    def header(dd, ox_, oy_):
        brand_title(dd, 160 + ox_, 34, 30)
        dd.text((160 + ox_, 70), name, font=serif(48), fill=WHITE)
    group(frame, hdr, -(1 - hdr) * 60, 0, header)
    tw = d.textlength(name, font=serif(48))
    if hdr > 0.01:
        d.rounded_rectangle([160, 136, 160 + tw * hdr, 142], 3, fill=RED)
    if st['kind'] != 'end':
        pos = f'{st["si"] + 1} / {len(SECTIONS)}'
        d.text((W - 80 - d.textlength(pos, font=font(28)), 56), pos, font=font(28), fill=MUTED)
        src = SOURCES.get(name)
        if src:
            s = f'Source: {src} · {CHECKED}'
            f = font(24, 'Medium')
            d.text((W - 80 - d.textlength(s, font=f), 96), s, font=f, fill=MUTED)
    # visual, cached once its animations are over
    static = ts > 1.4 and tsec > 0.7 and st['kind'] != 'calc' or (st['kind'] == 'calc' and ts > 1.4)
    vis = STATE['cache'].get(i) if static else None
    if vis is None:
        vis = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        VISUALS[st['kind']](vis, st['state'], st['prev'], a, ts)
        if st['k'] == 0 and a_sec < 0.99:
            vis.putalpha(vis.getchannel('A').point(lambda v: int(v * a_sec)))
            shifted = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            shifted.alpha_composite(vis, dest=(0, int((1 - a_sec) * 30)))
            vis = shifted
        if static:
            STATE['cache'] = {i: vis}
    frame.alpha_composite(vis)
    # caption
    for p in st['pieces']:
        if p['start'] <= t < p['end'] and not p.get('hidden'):
            caption(frame, p, t)
            break
    # progress bar with section ticks
    total = STATE['total']
    d.rectangle([0, H - 8, W, H], fill=(2, 40, 40))
    d.rectangle([0, H - 8, int(W * t / total), H], fill=GOLD)
    for s0, _ in STATE['sections'][1:-1]:
        x = int(W * s0 / total)
        d.rectangle([x - 1, H - 8, x + 1, H], fill=BG)
    return frame.convert('RGB')


def render_range(job):
    f0, f1, path = job
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-tune', 'grain',
                          '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
    for fr in range(f0, f1):
        p.stdin.write(render(fr / FPS).tobytes())
    p.stdin.close()
    assert p.wait() == 0
    return path


def stamp(t):
    ms = int(round(t * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--voice', default='af_heart')
    ap.add_argument('--speed', type=float, default=0.92)
    ap.add_argument('--models', default='.')
    ap.add_argument('--workers', type=int, default=os.cpu_count() or 2)
    ap.add_argument('--preview', type=float, help='render only this many seconds (for checking)')
    args = ap.parse_args()
    out = args.out
    cache = os.path.join(out, 'tts_cache')
    os.makedirs(cache, exist_ok=True)
    voice = mv.Voice(args.voice, args.models, args.speed)
    steps, sections, vtrack, total = build(voice, cache)
    import soundfile as sf
    sf.write(os.path.join(out, 'voice.wav'), vtrack, SR)
    bed, bsr = music_bed(total, [s for s, _ in sections[:-1]])
    sf.write(os.path.join(out, 'bed.wav'), bed, bsr)
    srt = []
    for st in steps:
        for p in st['pieces']:
            srt.append(f'{len(srt) + 1}\n{stamp(p["vstart"])} --> {stamp(p["vstart"] + p["vdur"] + 0.15)}\n'
                       f'{p["text"]}\n')
    open(os.path.join(out, 'chancenkarte.srt'), 'w').write('\n'.join(srt))
    length = min(total, args.preview) if args.preview else total
    nframes = int(math.ceil(length * FPS))
    parts = args.workers * 3
    bounds = [nframes * j // parts for j in range(parts + 1)]
    jobs = [(bounds[j], bounds[j + 1], os.path.join(out, f'part{j:02d}.mp4')) for j in range(parts)]
    with Pool(args.workers, initializer=init_worker, initargs=(steps, sections, total)) as pool:
        files = pool.map(render_range, jobs)
    lst = os.path.join(out, 'parts.txt')
    open(lst, 'w').write(''.join(f"file '{os.path.abspath(f)}'\n" for f in files))
    mp4 = os.path.join(out, 'chancenkarte.mp4')
    flt = ('[1:a]aresample=48000,asplit=2[v1][v2];'
           '[2:a][v1]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=400[m];'
           '[v2][m]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[a]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst,
                    '-i', os.path.join(out, 'voice.wav'), '-i', os.path.join(out, 'bed.wav'),
                    '-filter_complex', flt, '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac',
                    '-b:a', '192k', '-ar', '48000', '-t', f'{length:.3f}', '-movflags', '+faststart', mp4], check=True)
    for f in files:
        os.remove(f)
    print(f'{nframes} frames, {length:.1f} s -> {mp4}')
    for s0, name in sections[:-1]:
        s = int(s0)
        print(f'{s // 60}:{s % 60:02d} {name}')


if __name__ == '__main__':
    main()
