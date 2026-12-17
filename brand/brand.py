"""Brand kit for "Stamp by Stamp": palette, flat icons, ink stamps, logo,
banner, watermark, thumbnail style and a channel-page preview. Everything is
drawn in code (no stock art, only the Inter font, no flags or government
symbols).

    python3 brand.py [out_dir] [--name "Stamp by Stamp"] [--handle @StampByStamp]
"""
import argparse
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------- palette
PAPER = (247, 242, 233)      # warm notebook paper
PAPER2 = (236, 228, 214)
FADED = (214, 200, 180)      # faded stamp ink for backgrounds
INK = (24, 36, 66)           # deep ink blue: text
INK2 = (52, 70, 110)
CORAL = (240, 96, 70)        # main stamp ink
TEAL = (22, 150, 140)        # second stamp ink
PLUM = (122, 74, 140)        # third stamp ink
SUN = (247, 183, 51)         # highlights, coins
SKY = (128, 176, 232)
WHITE = (255, 255, 255)
MIST = (120, 132, 156)
PATH = (226, 200, 184)

FONT_DIR = '/usr/share/fonts/opentype/inter/'

NAME = 'Stamp by Stamp'
HANDLE = '@StampByStamp'
TAGLINE = 'Figuring out life in Germany, one stamp at a time'
RING = 'STAMP BY STAMP • STAMP BY STAMP • '


def font(size, weight='Bold', display=False):
    fam = 'InterDisplay' if display else 'Inter'
    return ImageFont.truetype(FONT_DIR + f'{fam}-{weight}.otf', int(size))


# ---------------------------------------------------------------- flat icons
# Each draws into a square box (x, y, s). Shared with the video renderer.

def icon_passport(d, x, y, s, cover=TEAL):
    w, h = s * 0.72, s * 0.95
    x0, y0 = x + (s - w) / 2, y + (s - h) / 2
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], s * 0.07, fill=cover)
    cx, cy, r = x0 + w / 2, y0 + h * 0.42, w * 0.24
    lw = max(2, int(s * 0.035))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=PAPER, width=lw)
    d.ellipse([cx - r * 0.45, cy - r, cx + r * 0.45, cy + r], outline=PAPER, width=lw)
    d.line([cx - r, cy, cx + r, cy], fill=PAPER, width=lw)
    d.rounded_rectangle([x0 + w * 0.22, y0 + h * 0.74, x0 + w * 0.78, y0 + h * 0.8], s * 0.02, fill=PAPER)


def icon_plane(d, x, y, s, color=CORAL, angle=-35):
    pts = [(0.5, 0.0), (0.42, 0.06), (0.1, 0.06), (-0.12, 0.42), (-0.22, 0.42), (-0.06, 0.06),
           (-0.34, 0.06), (-0.44, 0.2), (-0.5, 0.2), (-0.44, 0.0)]
    pts = pts + [(px, -py) for px, py in reversed(pts[1:-1])]
    a = math.radians(angle)
    cx, cy = x + s / 2, y + s / 2
    out = [(cx + (px * math.cos(a) - py * math.sin(a)) * s * 0.95,
            cy + (px * math.sin(a) + py * math.cos(a)) * s * 0.95) for px, py in pts]
    d.polygon(out, fill=color)


def icon_check(d, x, y, s, color=TEAL):
    d.ellipse([x, y, x + s, y + s], fill=color)
    lw = max(2, int(s * 0.12))
    d.line([(x + s * 0.27, y + s * 0.52), (x + s * 0.44, y + s * 0.68), (x + s * 0.74, y + s * 0.34)],
           fill=WHITE, width=lw, joint='curve')


def icon_document(d, x, y, s, check=True):
    w, h = s * 0.7, s * 0.9
    x0, y0 = x + s * 0.12, y + (s - h) / 2
    f = w * 0.24
    d.polygon([(x0, y0), (x0 + w - f, y0), (x0 + w, y0 + f), (x0 + w, y0 + h), (x0, y0 + h)], fill=WHITE)
    d.polygon([(x0 + w - f, y0), (x0 + w - f, y0 + f), (x0 + w, y0 + f)], fill=PAPER2)
    for i in range(4):
        ly = y0 + h * (0.3 + i * 0.14)
        d.rounded_rectangle([x0 + w * 0.15, ly, x0 + w * (0.85 if i % 2 == 0 else 0.6), ly + h * 0.05],
                            s * 0.02, fill=PAPER2)
    if check:
        icon_check(d, x0 + w * 0.6, y0 + h * 0.62, s * 0.42)


def icon_coin(d, x, y, s, label='€'):
    d.ellipse([x, y + s * 0.06, x + s, y + s * 1.06], fill=(214, 148, 28))
    d.ellipse([x, y, x + s, y + s], fill=SUN)
    d.ellipse([x + s * 0.12, y + s * 0.12, x + s * 0.88, y + s * 0.88], outline=(232, 160, 36),
              width=max(2, int(s * 0.04)))
    f = font(s * 0.5)
    tw = d.textlength(label, font=f)
    d.text((x + (s - tw) / 2, y + s * 0.2), label, font=f, fill=(140, 88, 10))


def icon_calendar(d, x, y, s):
    x0, y0, w, h = x + s * 0.08, y + s * 0.14, s * 0.84, s * 0.76
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], s * 0.08, fill=WHITE)
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h * 0.28], s * 0.08, fill=CORAL)
    d.rectangle([x0, y0 + h * 0.16, x0 + w, y0 + h * 0.28], fill=CORAL)
    for i in range(3):
        for j in range(4):
            cx, cy, r = x0 + w * (0.18 + j * 0.21), y0 + h * (0.45 + i * 0.18), s * 0.04
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=TEAL if (i, j) == (1, 2) else PAPER2)


def icon_pin(d, x, y, s, color=CORAL):
    cx, r, cy = x + s / 2, s * 0.3, y + s * 0.36
    d.polygon([(cx - r * 0.86, cy + r * 0.5), (cx + r * 0.86, cy + r * 0.5), (cx, y + s * 0.95)], fill=color)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    d.ellipse([cx - r * 0.42, cy - r * 0.42, cx + r * 0.42, cy + r * 0.42], fill=PAPER)


def icon_house(d, x, y, s, wall=SKY, roof=INK2):
    w = s * 0.62
    x0 = x + (s - w) / 2
    d.polygon([(x0 - s * 0.04, y + s * 0.42), (x + s / 2, y + s * 0.08), (x0 + w + s * 0.04, y + s * 0.42)],
              fill=roof)
    d.rectangle([x0, y + s * 0.4, x0 + w, y + s * 0.95], fill=wall)
    d.rectangle([x0 + w * 0.4, y + s * 0.66, x0 + w * 0.6, y + s * 0.95], fill=INK)


def icon_train(d, x, y, s, body=TEAL):
    x0, y0, w, h = x + s * 0.12, y + s * 0.1, s * 0.76, s * 0.7
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], s * 0.14, fill=body)
    d.rounded_rectangle([x0 + w * 0.12, y0 + h * 0.14, x0 + w * 0.88, y0 + h * 0.48], s * 0.05, fill=PAPER)
    for lx in (0.22, 0.78):
        cx, cy, r = x0 + w * lx, y0 + h * 0.72, s * 0.06
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SUN)


def icon_chat(d, x, y, s, color=CORAL):
    d.rounded_rectangle([x + s * 0.05, y + s * 0.12, x + s * 0.95, y + s * 0.72], s * 0.16, fill=color)
    d.polygon([(x + s * 0.25, y + s * 0.68), (x + s * 0.45, y + s * 0.68), (x + s * 0.2, y + s * 0.92)],
              fill=color)
    for i in range(3):
        cx, cy, r = x + s * (0.3 + i * 0.2), y + s * 0.42, s * 0.05
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE)


ICONS = {'passport': icon_passport, 'plane': icon_plane, 'document': icon_document, 'check': icon_check,
         'coin': icon_coin, 'calendar': icon_calendar, 'pin': icon_pin, 'house': icon_house,
         'train': icon_train, 'chat': icon_chat}


# ---------------------------------------------------------------- ink stamps

def ink_texture(layer, seed, strength=1.0):
    """Give a flat stamp layer a printed-ink look: uneven density and small gaps."""
    w, h = layer.size
    rnd = random.Random(seed)
    small = Image.new('L', (max(1, w // 6), max(1, h // 6)))
    small.putdata([int(255 * (1 - 0.3 * strength * rnd.random())) for _ in range(small.width * small.height)])
    grain = small.resize((w, h), Image.BILINEAR).filter(ImageFilter.GaussianBlur(max(1, w / 400)))
    speck = Image.new('L', (w, h), 255)
    sd = ImageDraw.Draw(speck)
    for _ in range(int(w * h / 1800 * strength)):
        x, y = rnd.random() * w, rnd.random() * h
        r = rnd.random() * w / 260 + 0.5
        sd.ellipse([x - r, y - r, x + r, y + r], fill=int(255 * rnd.random() * 0.4))
    layer.putalpha(ImageChops.multiply(layer.getchannel('A'), ImageChops.multiply(grain, speck)))
    return layer


def text_on_circle(img, text, cx, cy, radius, f, fill, center_deg=-90, full=True):
    """Write text clockwise around a circle, centred on center_deg (top = -90).
    With full=True the letters are spaced out to go evenly all the way round."""
    meas = ImageDraw.Draw(img)
    widths = [meas.textlength(ch, font=f) for ch in text]
    if full:
        extra = (2 * math.pi * radius - sum(widths)) / len(text)
        widths = [w + extra for w in widths]
    ang = math.radians(center_deg) - (sum(widths) / radius) / 2
    for ch, w in zip(text, widths):
        a = ang + (w / 2) / radius
        size = int(f.size * 1.8)
        tile = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        ImageDraw.Draw(tile).text((size / 2, size / 2), ch, font=f, fill=fill, anchor='mm')
        tile = tile.rotate(-math.degrees(a) - 90, resample=Image.BICUBIC)
        px, py = cx + radius * math.cos(a), cy + radius * math.sin(a)
        img.alpha_composite(tile, (int(px - size / 2), int(py - size / 2)))
        ang += w / radius


def round_stamp(size, color, ring_text, center='check', angle=-8, seed=1, center_text=None, ink=1.0):
    """A round rubber stamp as an RGBA image: double ring, text all the way round, centre mark."""
    S = size * 2
    layer = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    c, r = S / 2, S * 0.46
    d.ellipse([c - r, c - r, c + r, c + r], outline=color, width=int(S * 0.035))
    ri = r * 0.66
    d.ellipse([c - ri, c - ri, c + ri, c + ri], outline=color, width=int(S * 0.018))
    rt = (r + ri) / 2
    # fit the ring text to the full circle
    fs = S * 0.09
    f = font(fs, 'Black')
    while d.textlength(ring_text, font=f) > 2 * math.pi * rt * 0.98 and fs > 6:
        fs *= 0.96
        f = font(fs, 'Black')
    text_on_circle(layer, ring_text, c, c, rt, f, color, -90)
    if center == 'check':
        lw = int(S * 0.075)
        pts = [(c - ri * 0.5, c + ri * 0.04), (c - ri * 0.12, c + ri * 0.4), (c + ri * 0.55, c - ri * 0.36)]
        d.line(pts, fill=color, width=lw, joint='curve')
        for (px, py) in (pts[0], pts[-1]):
            d.ellipse([px - lw / 2, py - lw / 2, px + lw / 2, py + lw / 2], fill=color)
    elif center == 'text' and center_text:
        lines = center_text.split('\n')
        fs = S * (0.17 if len(lines) == 1 else 0.13)
        fc = font(fs, 'Black', display=True)
        while max(d.textlength(ln, font=fc) for ln in lines) > ri * 1.55:
            fs *= 0.93
            fc = font(fs, 'Black', display=True)
        y = c - (len(lines) - 1) * fs * 0.55
        for ln in lines:
            d.text((c, y), ln, font=fc, fill=color, anchor='mm')
            y += fs * 1.1
    if ink:
        ink_texture(layer, seed, ink)
    layer = layer.rotate(angle, resample=Image.BICUBIC)
    return layer.resize((size, size), Image.LANCZOS)


def rect_stamp(text, color, height=120, angle=6, seed=3, tick=True, ink=0.6):
    """A rectangular stamp ('ANMELDUNG' with a tick): double border, bold caps."""
    s = 2
    f = font(height * 0.42 * s, 'Black', display=True)
    tw = ImageDraw.Draw(Image.new('RGBA', (1, 1))).textlength(text, font=f)
    H = int(height * s)
    pad = H * 0.3
    tick_w = H * 0.55 if tick else 0
    W = int(tw + pad * 2 + tick_w)
    o = 20
    layer = Image.new('RGBA', (W + 2 * o, H + 2 * o), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([o, o, o + W, o + H], H * 0.14, outline=color, width=int(H * 0.07))
    d.rounded_rectangle([o + H * 0.12, o + H * 0.12, o + W - H * 0.12, o + H - H * 0.12], H * 0.08,
                        outline=color, width=int(H * 0.025))
    d.text((o + pad, o + H / 2), text, font=f, fill=color, anchor='lm')
    if tick:
        tx = o + pad + tw + H * 0.1
        lw = int(H * 0.08)
        d.line([(tx, o + H * 0.52), (tx + H * 0.14, o + H * 0.66), (tx + H * 0.36, o + H * 0.32)], fill=color,
               width=lw, joint='curve')
    if ink:
        ink_texture(layer, seed, ink)
    layer = layer.rotate(angle, resample=Image.BICUBIC, expand=True)
    return layer.resize((layer.width // s, layer.height // s), Image.LANCZOS)


def paste(base, stamp_img, cx, cy):
    base.alpha_composite(stamp_img, (int(cx - stamp_img.width / 2), int(cy - stamp_img.height / 2)))


def dotted_path(d, pts, color=PATH, r=5, gap=26):
    """Dots along a polyline: the 'journey' line between stamps."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.dist((x0, y0), (x1, y1)) / gap))
        for i in range(n):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            d.ellipse([x - r, y - r, x + r, y + r], fill=color)


def paper(w, h):
    """Warm paper with a faint dot grid, like a travel journal."""
    img = Image.new('RGBA', (w, h), PAPER + (255,))
    d = ImageDraw.Draw(img)
    step = max(24, w // 60)
    for y in range(step // 2, h, step):
        for x in range(step // 2, w, step):
            d.ellipse([x - 1.6, y - 1.6, x + 1.6, y + 1.6], fill=(224, 214, 198))
    return img


# ---------------------------------------------------------------- logo

def logo(size=800):
    img = paper(size, size)
    paste(img, round_stamp(int(size * 0.94), CORAL, RING, angle=-8, seed=11, ink=0.25), size / 2, size / 2)
    return img.convert('RGB')


def watermark(size=150):
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    paste(img, round_stamp(size, CORAL, RING, angle=-8, ink=0), size / 2, size / 2)
    return img


# ---------------------------------------------------------------- banner

def banner(name, tagline):
    W, H = 2560, 1440
    img = paper(W, H)
    d = ImageDraw.Draw(img)
    # faded stamps on the parts only TVs show
    paste(img, round_stamp(340, FADED, RING, angle=18, seed=21), 260, 230)
    paste(img, rect_stamp('WELCOME', FADED, 110, angle=-6, seed=22, tick=False), 2230, 240)
    paste(img, rect_stamp('NEXT STOP', FADED, 110, angle=5, seed=23, tick=False), 1300, 1230)
    paste(img, round_stamp(260, FADED, 'ONE STEP AT A TIME • ', angle=-12, seed=24), 2330, 1180)
    # journey on the desktop strip (y 508..931), outside the mobile area
    dotted_path(d, [(60, 900), (220, 640), (420, 830), (560, 760)])
    dotted_path(d, [(2010, 640), (2200, 620), (2330, 830), (2520, 700)])
    paste(img, rect_stamp('VISA', TEAL, 92, angle=-9, seed=5), 230, 640)
    paste(img, round_stamp(200, PLUM, 'BANK ACCOUNT • OPENED • ', angle=12, seed=8), 400, 830)
    paste(img, rect_stamp('ANMELDUNG', CORAL, 80, angle=7, seed=9), 2230, 610)
    paste(img, round_stamp(190, TEAL, 'FIRST JOB • GERMANY • ', angle=-14, seed=12), 2410, 840)
    # main block inside the mobile-safe area: x 507..2053, y 508..931
    paste(img, round_stamp(300, CORAL, RING, angle=-8, seed=11, ink=0.5), 712, 712)
    f1 = font(126, 'Black', display=True)
    d.text((892, 600), name, font=f1, fill=INK)
    nw = d.textlength(name, font=f1)
    d.text((898, 748), tagline, font=font(38, 'Medium'), fill=INK2)
    chip = 'NEW VIDEO EVERY WEEK'
    f3 = font(26)
    tw = d.textlength(chip, font=f3)
    d.rounded_rectangle([898, 814, 898 + tw + 52, 862], 24, fill=TEAL)
    d.text((924, 822), chip, font=f3, fill=WHITE)
    ix = 892 + nw + 40
    if ix + 130 < 2050:
        icon_plane(d, ix + 10, 584, 104)
        icon_passport(d, ix + 30, 680, 104)
    return img.convert('RGB')


# ---------------------------------------------------------------- thumbnail style

def thumbnail(big='NO JOB OFFER?', small='Germany Opportunity Card', stamp_text='6\nPOINTS?',
              stamp_ring='CHANCENKARTE • GERMANY • ', stamp_color=CORAL, tag='STAMP 1'):
    W, H = 1280, 720
    img = paper(W, H)
    d = ImageDraw.Draw(img)
    d.ellipse([820, -160, 1480, 500], fill=(250, 224, 212))
    dotted_path(d, [(760, 660), (900, 600), (1010, 640)], r=4, gap=20)
    icon_passport(d, 1030, 420, 220)
    icon_plane(d, 1150, 26, 120)
    paste(img, round_stamp(420, stamp_color, stamp_ring, center='text', center_text=stamp_text, angle=-10,
                           seed=31), 950, 280)
    lines = big.split(' ', 1) if (len(big) > 10 and ' ' in big) else [big]
    size = 128
    while size > 60 and max(d.textlength(ln, font=font(size, 'Black', display=True)) for ln in lines) > 680:
        size -= 4
    f = font(size, 'Black', display=True)
    tf = font(30)
    d.rounded_rectangle([56, 70, 56 + d.textlength(tag, font=tf) + 48, 120], 25, fill=TEAL)
    d.text((80, 77), tag, font=tf, fill=WHITE)
    y = 160 if len(lines) > 1 else 230
    for ln in lines:
        d.text((52, y), ln, font=f, fill=INK)
        y += size + 6
    fs = font(42)
    d.rounded_rectangle([56, y + 24, 56 + d.textlength(small, font=fs) + 56, y + 94], 14, fill=CORAL)
    d.text((84, y + 33), small, font=fs, fill=WHITE)
    return img.convert('RGB')


# ---------------------------------------------------------------- channel page preview

def channel_preview(name, handle, banner_img, logo_img, thumbs):
    W, H = 1440, 1000
    img = Image.new('RGB', (W, H), (15, 15, 15))
    d = ImageDraw.Draw(img)
    img.paste(banner_img.crop((0, 508, 2560, 931)).resize((1280, 212), Image.LANCZOS), (80, 40))
    lg = logo_img.resize((160, 160), Image.LANCZOS)
    mask = Image.new('L', (160, 160), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 159, 159], fill=255)
    img.paste(lg, (80, 280), mask)
    d.text((270, 290), name, font=font(44), fill=WHITE)
    d.text((270, 350), f'{handle}  ·  new channel', font=font(24, 'Medium'), fill=(170, 170, 170))
    d.text((270, 390), TAGLINE, font=font(24, 'Medium'), fill=(170, 170, 170))
    d.rounded_rectangle([270, 430, 410, 474], 22, fill=WHITE)
    d.text((294, 439), 'Subscribe', font=font(22), fill=(15, 15, 15))
    for i, tab in enumerate(['Home', 'Videos', 'Shorts', 'Playlists']):
        d.text((80 + i * 150, 510), tab, font=font(24, 'SemiBold'), fill=WHITE if i == 0 else (170, 170, 170))
    d.line([80, 552, 1360, 552], fill=(60, 60, 60), width=2)
    d.rectangle([80, 549, 150, 552], fill=WHITE)
    d.text((80, 580), 'Getting to Germany', font=font(28), fill=WHITE)
    for i, (th, title, sub) in enumerate(thumbs):
        x = 80 + i * 440
        img.paste(th.resize((400, 225), Image.LANCZOS), (x, 630))
        d.text((x, 870), title[:34] + ('…' if len(title) > 34 else ''), font=font(22, 'SemiBold'), fill=WHITE)
        d.text((x, 904), sub, font=font(20, 'Medium'), fill=(170, 170, 170))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out', nargs='?', default='.')
    ap.add_argument('--name', default=NAME)
    ap.add_argument('--handle', default=HANDLE)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    lg = logo()
    lg.save(os.path.join(args.out, 'logo.png'))
    watermark().save(os.path.join(args.out, 'watermark.png'))
    bn = banner(args.name, TAGLINE)
    bn.save(os.path.join(args.out, 'banner.png'))
    t1 = thumbnail()
    t1.save(os.path.join(args.out, 'thumbnail-video1.png'))
    t2 = thumbnail('BLOCKED ACCOUNT', 'Step by step', 'PROOF\nOF FUNDS', 'SPERRKONTO • GERMANY • ', TEAL, 'STAMP 2')
    t3 = thumbnail('ANMELDUNG', 'Your first week in Germany', 'FORM\nDONE', 'REGISTRATION • GERMANY • ', PLUM,
                   'STAMP 3')
    thumbs = [(t1, 'Germany Without a Job Offer? Chancenkarte Explained Simply', 'New'),
              (t2, 'Blocked Account for Germany, Step by Step', 'Coming soon'),
              (t3, 'Anmeldung: The Form, Line by Line', 'Coming soon')]
    channel_preview(args.name, args.handle, bn, lg, thumbs).save(os.path.join(args.out, 'channel-preview.png'))
    chk = bn.copy()
    d = ImageDraw.Draw(chk)
    d.rectangle([0, 508, 2559, 931], outline=(0, 160, 255), width=6)
    d.rectangle([507, 508, 2053, 931], outline=(255, 0, 120), width=6)
    chk.save(os.path.join(args.out, 'banner-safe-areas.png'))
    print('done')


if __name__ == '__main__':
    main()
