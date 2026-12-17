"""Stampy: the channel mascot, a cute rubber stamp with a face.

Draws the character (with squash/stretch, blink and mood for animation),
three logo options, and an animated intro (MP4 + GIF) where Stampy hops,
stamps a tick and the channel name pops in.

    python3 mascot.py [out_dir]
"""
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brand import (CORAL, INK, PAPER, PLUM, SUN, TEAL, WHITE, font, ink_texture,  # noqa: E402
                   paper, round_stamp, paste, text_on_circle)

# mascot colours
BODY = (38, 178, 166)        # teal body
BODY_DARK = (24, 140, 131)
BODY_LIGHT = (110, 214, 202)
HANDLE = (255, 122, 92)      # coral handle
HANDLE_DARK = (226, 90, 64)
KNOB = (255, 200, 64)        # sunny knob
KNOB_LIGHT = (255, 232, 150)
BASE = (58, 52, 110)         # deep plum base plate
PAD = (240, 96, 70)          # ink pad (coral)
CHEEK = (255, 140, 150)
EYE = (30, 34, 56)
BG_SUN = (255, 214, 102)
BG_PINK = (255, 190, 196)
BG_MINT = (178, 236, 224)
BG_LILAC = (214, 200, 245)


def ell(d, cx, cy, rx, ry, **kw):
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], **kw)


def sparkle(d, cx, cy, r, color):
    """Four-point sparkle star."""
    pts = []
    for i in range(8):
        a = math.pi / 4 * i - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.28
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=color)


def heart(d, cx, cy, s, color):
    ell(d, cx - s * 0.25, cy - s * 0.1, s * 0.27, s * 0.27, fill=color)
    ell(d, cx + s * 0.25, cy - s * 0.1, s * 0.27, s * 0.27, fill=color)
    d.polygon([(cx - s * 0.5, cy - s * 0.02), (cx + s * 0.5, cy - s * 0.02), (cx, cy + s * 0.5)], fill=color)


def stampy(d, cx, base_y, h=1.0, squash=1.0, blink=0.0, mood='happy', look=0.0, arm=0.0, shadow=(222, 208, 186)):
    """Draw Stampy standing with the bottom of the ink pad at base_y.
    h: overall scale (1.0 = about 640 px tall). squash < 1 squashes (wider, shorter).
    blink: 0 open .. 1 closed. mood: 'happy' | 'wow' | 'wink'. look: -1..1 pupils left/right.
    arm: 0 down .. 1 waving."""
    sx, sy = h / math.sqrt(squash), h * squash
    pad_h, base_h, body_h, neck_h, knob_r = 34 * sy, 70 * sy, 300 * sy, 70 * sy, 78 * h
    bw = 460 * sx            # body width
    y = base_y
    # shadow
    ell(d, cx, base_y + 10 * h, 280 * sx, 26 * h, fill=shadow)
    # ink pad
    d.rounded_rectangle([cx - bw * 0.56, y - pad_h, cx + bw * 0.56, y], 14 * h, fill=PAD)
    y -= pad_h
    # base plate
    d.rounded_rectangle([cx - bw * 0.6, y - base_h, cx + bw * 0.6, y + 6 * h], 26 * h, fill=BASE)
    d.rounded_rectangle([cx - bw * 0.52, y - base_h + 12 * sy, cx + bw * 0.52, y - base_h + 26 * sy], 8 * h,
                        fill=(88, 80, 150))
    y -= base_h
    # arms (little rounded stubs on the sides of the body)
    ay = y - body_h * 0.42
    for side in (-1, 1):
        lift = arm if side == 1 else 0
        x0 = cx + side * bw * 0.5
        ex = x0 + side * 70 * sx
        ey = ay + 60 * sy - lift * 150 * sy
        d.line([(x0, ay), (ex, ey)], fill=BODY_DARK, width=int(34 * h))
        ell(d, ex, ey, 26 * h, 26 * h, fill=BODY_DARK)
    # body
    top = y - body_h
    d.rounded_rectangle([cx - bw / 2, top, cx + bw / 2, y + 10 * h], 110 * h, fill=BODY)
    d.rounded_rectangle([cx - bw / 2 + 26 * h, top + 22 * sy, cx - bw / 2 + 70 * h, top + 120 * sy], 22 * h,
                        fill=BODY_LIGHT)   # shine
    # face
    fy = top + body_h * 0.46
    ex_off, er = 92 * sx, 46 * h
    for side in (-1, 1):
        ex = cx + side * ex_off
        closed = blink > 0.6 or (mood == 'wink' and side == 1)
        if closed:
            d.arc([ex - er, fy - er * 0.6, ex + er, fy + er * 0.9], 200, 340, fill=EYE, width=int(12 * h))
        else:
            ry = er * (1.12 - 0.9 * blink)
            ell(d, ex, fy, er * 0.86, ry, fill=EYE)
            px = ex + look * er * 0.22
            ell(d, px + er * 0.26, fy - ry * 0.36, er * 0.3, er * 0.3 * (ry / er), fill=WHITE)
            ell(d, px - er * 0.22, fy + ry * 0.3, er * 0.13, er * 0.13 * (ry / er), fill=WHITE)
        ell(d, cx + side * (ex_off + 62 * sx), fy + 66 * sy, 40 * h, 24 * h, fill=CHEEK)
    # mouth
    my = fy + 62 * sy
    if mood == 'wow':
        ell(d, cx, my + 14 * h, 30 * h, 36 * h * squash, fill=EYE)
        ell(d, cx, my + 30 * h, 18 * h, 12 * h, fill=(255, 120, 130))
    else:
        d.chord([cx - 56 * sx, my - 34 * sy, cx + 56 * sx, my + 50 * sy], 0, 180, fill=EYE)
        ell(d, cx, my + 34 * sy, 26 * sx, 12 * sy, fill=(255, 120, 130))
    # neck
    d.rounded_rectangle([cx - 46 * sx, top - neck_h, cx + 46 * sx, top + 20 * h], 22 * h, fill=HANDLE)
    d.rectangle([cx - 46 * sx, top - neck_h * 0.45, cx + 46 * sx, top - neck_h * 0.25], fill=HANDLE_DARK)
    # knob
    ky = top - neck_h - knob_r * 0.8
    ell(d, cx, ky, knob_r * 1.05, knob_r, fill=KNOB)
    ell(d, cx - knob_r * 0.32, ky - knob_r * 0.34, knob_r * 0.3, knob_r * 0.2, fill=KNOB_LIGHT)
    return ky - knob_r      # top of the character


def supersample(w, h, fn, k=3, bg=(0, 0, 0, 0)):
    img = Image.new('RGBA', (w * k, h * k), bg)
    fn(img, ImageDraw.Draw(img, 'RGBA'), k)
    return img.resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------- logo options

def logo_mascot(size=800):
    """Option A: Stampy on a sunny circle with sparkles and a little stamped heart."""
    def fn(img, d, k):
        S = size * k
        d.rectangle([0, 0, S, S], fill=BG_SUN)
        ell(d, S * 0.5, S * 1.02, S * 0.62, S * 0.36, fill=(255, 196, 80))
        for (x, y, r, c) in [(0.16, 0.22, 0.05, WHITE), (0.84, 0.3, 0.04, CORAL), (0.2, 0.62, 0.03, TEAL),
                             (0.86, 0.66, 0.035, WHITE)]:
            sparkle(d, S * x, S * y, S * r, c)
        for (x, y, r, c) in [(0.3, 0.12, 0.012, CORAL), (0.72, 0.14, 0.01, TEAL), (0.1, 0.44, 0.01, PLUM),
                             (0.9, 0.48, 0.012, PLUM)]:
            ell(d, S * x, S * y, S * r, S * r, fill=c)
        heart(d, S * 0.79, S * 0.83, S * 0.06, CORAL)
        stampy(d, S * 0.48, S * 0.86, h=S / 1000 * 0.98, mood='happy', look=0.2, shadow=(240, 170, 60))
    return supersample(size, size, fn, bg=BG_SUN + (255,)).convert('RGB')


def logo_face(size=800):
    """Option B: close-up of Stampy's face, best at tiny sizes."""
    def fn(img, d, k):
        S = size * k
        d.rectangle([0, 0, S, S], fill=BG_PINK)
        for (x, y, r, c) in [(0.18, 0.2, 0.05, WHITE), (0.84, 0.22, 0.04, SUN), (0.86, 0.78, 0.035, WHITE)]:
            sparkle(d, S * x, S * y, S * r, c)
        stampy(d, S * 0.5, S * 1.18, h=S / 1000 * 1.55, mood='wink', look=0.0)
    return supersample(size, size, fn, bg=BG_PINK + (255,)).convert('RGB')


def logo_badge(size=800):
    """Option C: Stampy inside a colourful stamp ring with the channel name around it."""
    def fn(img, d, k):
        S = size * k
        d.rectangle([0, 0, S, S], fill=BG_MINT)
        c, r = S / 2, S * 0.47
        ell(d, c, c, r, r, fill=WHITE)
        ell(d, c, c, r, r, outline=CORAL, width=int(S * 0.03))
        ri = r * 0.74
        ell(d, c, c, ri, ri, fill=BG_SUN)
        ell(d, c, c, ri, ri, outline=CORAL, width=int(S * 0.012))
        f = font(S * 0.07, 'Black')
        text_on_circle(img, 'STAMP BY STAMP ★ STAMP BY STAMP ★ ', c, c, (r + ri) / 2, f, CORAL)
        # clip Stampy to the inner circle
        layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
        stampy(ImageDraw.Draw(layer, 'RGBA'), c, c + ri * 0.9, h=S / 1000 * 0.7, mood='happy', arm=1.0, shadow=(236, 178, 70))
        mask = Image.new('L', img.size, 0)
        ImageDraw.Draw(mask).ellipse([c - ri + 6 * k, c - ri + 6 * k, c + ri - 6 * k, c + ri - 6 * k], fill=255)
        layer.putalpha(Image.composite(layer.getchannel('A'), mask, mask))
        img.alpha_composite(layer)
    return supersample(size, size, fn, bg=BG_MINT + (255,)).convert('RGB')


# ---------------------------------------------------------------- animated intro

def ease_out_back(t, s=1.70158):
    t -= 1
    return t * t * ((s + 1) * t + s) + 1


def intro_frame(t, W=1920, H=1080):
    """2.8 s: Stampy drops in, squashes, stamps a tick, the name pops in."""
    k = 1
    img = paper(W, H)
    d = ImageDraw.Draw(img, 'RGBA')
    cx, ground = W * 0.47, H * 0.64
    # timeline
    if t < 0.45:                      # fall in
        p = t / 0.45
        y = ground - (1 - p * p) * 700
        squash = 1.12
    elif t < 0.6:                     # squash on landing
        p = (t - 0.45) / 0.15
        y = ground
        squash = 1 - 0.28 * math.sin(p * math.pi)
    elif t < 0.95:                    # little hop up
        p = (t - 0.6) / 0.35
        y = ground - math.sin(p * math.pi) * 120
        squash = 1.06 if p < 0.5 else 1.0
    elif t < 1.1:                     # STAMP!
        p = (t - 0.95) / 0.15
        y = ground
        squash = 1 - 0.32 * math.sin(p * math.pi)
    else:
        y = ground
        squash = 1 + 0.03 * math.sin((t - 1.1) * 6)
    stamped = t >= 1.0
    # stamp imprint and burst, to the right of Stampy
    if stamped:
        p = min(1, (t - 1.0) / 0.25)
        sz = int(300 * (0.6 + 0.4 * ease_out_back(p)))
        st = round_stamp(sz, CORAL, 'STAMP BY STAMP ★ STAMP BY STAMP ★ ', angle=-10, seed=5)
        if p < 1:
            st.putalpha(st.getchannel('A').point(lambda v: int(v * p)))
        paste(img, st, W * 0.60, H * 0.36)
        if t < 1.5:
            bp = (t - 1.0) / 0.5
            for i in range(10):
                a = i / 10 * 2 * math.pi
                r0, r1 = 110 + bp * 100, 135 + bp * 150
                bx, by = W * 0.60, H * 0.36
                d.line([(bx + r0 * math.cos(a), by + r0 * math.sin(a)), (bx + r1 * math.cos(a), by + r1 * math.sin(a))],
                       fill=SUN, width=10)
    blink = 1.0 if 2.2 < t < 2.32 else 0.0
    mood = 'wow' if 0.95 <= t < 1.3 else 'happy'
    arm = min(1, max(0, (t - 1.4) / 0.3)) * (0.7 + 0.3 * math.sin(t * 12)) if t > 1.4 else 0
    stampy(d, cx - 120, y, h=0.62, squash=squash, blink=blink, mood=mood, arm=arm)
    # name pops in
    if t > 1.25:
        p = min(1, (t - 1.25) / 0.35)
        s = ease_out_back(p)
        f = font(int(120 * s) + 1, 'Black', display=True)
        name = 'Stamp by Stamp'
        d.text((W / 2, H * 0.76), name, font=f, fill=INK, anchor='mm')
        if t > 1.55:
            p2 = min(1, (t - 1.55) / 0.3)
            f2 = font(46, 'SemiBold')
            tag = 'Figuring out life in Germany, one stamp at a time'
            x0 = (W - d.textlength(tag, font=f2)) / 2
            d.text((x0, H * 0.87), tag[:int(len(tag) * p2)], font=f2, fill=(52, 70, 110), anchor='lm')
    # sparkles twinkle
    for i, (sx, sy, sc) in enumerate([(0.12, 0.2, WHITE), (0.9, 0.18, SUN), (0.82, 0.82, TEAL), (0.08, 0.72, CORAL)]):
        r = 26 + 10 * math.sin(t * 5 + i * 1.7)
        sparkle(d, W * sx, H * sy, r, sc if sc != WHITE else SUN)
    return img.convert('RGB')


def render_intro(out, seconds=2.8, fps=30, W=1920, H=1080):
    mp4 = os.path.join(out, 'intro.mp4')
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                          '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', mp4],
                         stdin=subprocess.PIPE)
    frames = []
    for i in range(int(seconds * fps)):
        fr = intro_frame(i / fps, W, H)
        p.stdin.write(fr.tobytes())
        if i % 2 == 0:
            frames.append(fr.resize((640, 360), Image.LANCZOS))
    p.stdin.close()
    p.wait()
    frames[0].save(os.path.join(out, 'intro.gif'), save_all=True, append_images=frames[1:], duration=66, loop=0)
    return mp4


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    a, b, c = logo_mascot(), logo_face(), logo_badge()
    a.save(os.path.join(out, 'logo-A-stampy.png'))
    b.save(os.path.join(out, 'logo-B-face.png'))
    c.save(os.path.join(out, 'logo-C-badge.png'))
    # comparison sheet: each option large, and as YouTube shows it (circle, small)
    sheet = Image.new('RGB', (1500, 760), (24, 24, 24))
    d = ImageDraw.Draw(sheet)
    for i, (img, label) in enumerate([(a, 'A  Stampy'), (b, 'B  Face close-up'), (c, 'C  Stamp badge')]):
        x = 30 + i * 490
        big = img.resize((440, 440), Image.LANCZOS)
        m = Image.new('L', (440, 440), 0)
        ImageDraw.Draw(m).ellipse([0, 0, 439, 439], fill=255)
        sheet.paste(big, (x, 30), m)
        for j, sz in enumerate((88, 48, 24)):
            sm = img.resize((sz, sz), Image.LANCZOS)
            mm = Image.new('L', (sz, sz), 0)
            ImageDraw.Draw(mm).ellipse([0, 0, sz - 1, sz - 1], fill=255)
            sheet.paste(sm, (x + 40 + j * 130, 520 + (88 - sz) // 2), mm)
        d.text((x + 220, 680), label, font=font(34), fill=WHITE, anchor='mm')
    sheet.save(os.path.join(out, 'logo-options.png'))
    render_intro(out)
    print('done')


if __name__ == '__main__':
    main()
