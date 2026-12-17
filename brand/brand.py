"""Brand kit for the channel: palette, flat icons, logo, banner, watermark,
thumbnail style and a channel-page preview. Everything is drawn in code
(no stock art, no fonts other than Inter, no government symbols).

    python3 brand.py [out_dir] [--name "Germany Decoded"]
"""
import argparse
import math
import os

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 236)      # warm off-white background
PAPER2 = (238, 231, 220)     # darker paper for shapes
INK = (20, 33, 61)           # deep ink blue: text, logo
INK2 = (44, 62, 102)
CORAL = (255, 107, 74)       # main accent
TEAL = (31, 163, 154)        # second accent
SUN = (255, 193, 69)         # highlights, coins
SKY = (128, 176, 232)
WHITE = (255, 255, 255)
MIST = (120, 132, 156)

FONT_DIR = '/usr/share/fonts/opentype/inter/'

NAME = 'Germany Decoded'
TAGLINE = 'Visas, jobs and life in Germany, explained step by step'


def font(size, weight='Bold', display=False):
    fam = 'InterDisplay' if display else 'Inter'
    return ImageFont.truetype(FONT_DIR + f'{fam}-{weight}.otf', size)


# ---------------------------------------------------------------- icons
# Each icon draws into a square box (x, y, s) on an ImageDraw. Flat, two or
# three colors, rounded shapes. Shared with the video renderer.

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
    # top view, pointing right, rotated by angle (degrees)
    pts = [(0.5, 0.0), (0.42, 0.06), (0.1, 0.06), (-0.12, 0.42), (-0.22, 0.42), (-0.06, 0.06),
           (-0.34, 0.06), (-0.44, 0.2), (-0.5, 0.2), (-0.44, 0.0)]
    pts = pts + [(px, -py) for px, py in reversed(pts[1:-1])]
    a = math.radians(angle)
    cx, cy = x + s / 2, y + s / 2
    out = []
    for px, py in pts:
        rx = px * math.cos(a) - py * math.sin(a)
        ry = px * math.sin(a) + py * math.cos(a)
        out.append((cx + rx * s * 0.95, cy + ry * s * 0.95))
    d.polygon(out, fill=color)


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


def icon_check(d, x, y, s, color=TEAL):
    d.ellipse([x, y, x + s, y + s], fill=color)
    lw = max(2, int(s * 0.12))
    d.line([(x + s * 0.27, y + s * 0.52), (x + s * 0.44, y + s * 0.68), (x + s * 0.74, y + s * 0.34)],
           fill=WHITE, width=lw, joint='curve')


def icon_coin(d, x, y, s, label='€'):
    d.ellipse([x, y + s * 0.06, x + s, y + s * 1.06], fill=(222, 156, 34))
    d.ellipse([x, y, x + s, y + s], fill=SUN)
    d.ellipse([x + s * 0.12, y + s * 0.12, x + s * 0.88, y + s * 0.88], outline=(240, 170, 40),
              width=max(2, int(s * 0.04)))
    f = font(int(s * 0.5))
    tw = d.textlength(label, font=f)
    d.text((x + (s - tw) / 2, y + s * 0.2), label, font=f, fill=(150, 95, 10))


def icon_calendar(d, x, y, s):
    x0, y0, w, h = x + s * 0.08, y + s * 0.14, s * 0.84, s * 0.76
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], s * 0.08, fill=WHITE)
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h * 0.28], s * 0.08, fill=CORAL)
    d.rectangle([x0, y0 + h * 0.16, x0 + w, y0 + h * 0.28], fill=CORAL)
    for i in range(3):
        for j in range(4):
            cx = x0 + w * (0.18 + j * 0.21)
            cy = y0 + h * (0.45 + i * 0.18)
            r = s * 0.04
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=TEAL if (i, j) == (1, 2) else PAPER2)
    for k in (0.3, 0.7):
        d.rounded_rectangle([x0 + w * k - s * 0.03, y0 - s * 0.06, x0 + w * k + s * 0.03, y0 + s * 0.08],
                            s * 0.03, fill=INK)


def icon_pin(d, x, y, s, color=CORAL):
    cx, r = x + s / 2, s * 0.3
    cy = y + s * 0.36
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
    for wx in (0.12, 0.7):
        d.rectangle([x0 + w * wx, y + s * 0.5, x0 + w * (wx + 0.18), y + s * 0.62], fill=PAPER)


def icon_train(d, x, y, s, body=TEAL):
    x0, y0, w, h = x + s * 0.12, y + s * 0.1, s * 0.76, s * 0.7
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], s * 0.14, fill=body)
    d.rounded_rectangle([x0 + w * 0.12, y0 + h * 0.14, x0 + w * 0.88, y0 + h * 0.48], s * 0.05, fill=PAPER)
    for lx in (0.22, 0.78):
        cx, cy, r = x0 + w * lx, y0 + h * 0.72, s * 0.06
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SUN)
    d.line([(x0 + w * 0.2, y0 + h), (x0 + w * 0.05, y + s * 0.95)], fill=INK, width=max(2, int(s * 0.04)))
    d.line([(x0 + w * 0.8, y0 + h), (x0 + w * 0.95, y + s * 0.95)], fill=INK, width=max(2, int(s * 0.04)))


def icon_briefcase(d, x, y, s, color=INK2):
    x0, y0, w, h = x + s * 0.08, y + s * 0.28, s * 0.84, s * 0.6
    d.rounded_rectangle([x0 + w * 0.32, y0 - s * 0.14, x0 + w * 0.68, y0 + s * 0.04], s * 0.05,
                        outline=color, width=max(2, int(s * 0.06)))
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], s * 0.08, fill=color)
    d.rectangle([x0, y0 + h * 0.38, x0 + w, y0 + h * 0.46], fill=SUN)


def icon_chat(d, x, y, s, color=CORAL):
    d.rounded_rectangle([x + s * 0.05, y + s * 0.12, x + s * 0.95, y + s * 0.72], s * 0.16, fill=color)
    d.polygon([(x + s * 0.25, y + s * 0.68), (x + s * 0.45, y + s * 0.68), (x + s * 0.2, y + s * 0.92)],
              fill=color)
    for i in range(3):
        cx, cy, r = x + s * (0.3 + i * 0.2), y + s * 0.42, s * 0.05
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE)


ICONS = {'passport': icon_passport, 'plane': icon_plane, 'document': icon_document, 'check': icon_check,
         'coin': icon_coin, 'calendar': icon_calendar, 'pin': icon_pin, 'house': icon_house,
         'train': icon_train, 'briefcase': icon_briefcase, 'chat': icon_chat}


def supersampled(w, h, draw_fn, scale=3, bg=PAPER, mode='RGB'):
    """Draw at scale x size, then shrink: smooth edges on every shape."""
    img = Image.new(mode, (w * scale, h * scale), bg)
    draw_fn(img, ImageDraw.Draw(img), scale)
    return img.resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------- logo

def draw_mark(d, cx, cy, r, k=1):
    """The logo mark: an ink circle holding a coral G. The G's bar runs out to
    the right as an arrow (moving forward), and a teal dot sits in the G's
    opening (the 'decoded' moment)."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=INK)
    rr = r * 0.5
    lw = r * 0.19
    box = [cx - rr, cy - rr, cx + rr, cy + rr]
    # arc from the right middle (0 deg), clockwise through bottom, left and top, stopping at the top right
    d.arc(box, 0, 305, fill=CORAL, width=int(lw))
    # round the free end
    ea = math.radians(305)
    mid = rr - lw / 2
    ex, ey = cx + mid * math.cos(ea), cy + mid * math.sin(ea)
    d.ellipse([ex - lw / 2, ey - lw / 2, ex + lw / 2, ey + lw / 2], fill=CORAL)
    # bar from the centre out through the right side, ending in an arrowhead
    by = cy + lw * 0.02
    d.rectangle([cx - rr * 0.05, by - lw / 2, cx + rr * 1.02, by + lw / 2], fill=CORAL)
    tip = cx + rr * 1.55
    d.polygon([(cx + rr * 0.92, by - lw * 1.2), (tip, by), (cx + rr * 0.92, by + lw * 1.2)], fill=CORAL)
    # decoded dot, in the opening of the G
    da = math.radians(330)
    dr = r * 0.1
    dx, dy = cx + mid * 1.02 * math.cos(da), cy + mid * 1.02 * math.sin(da)
    d.ellipse([dx - dr, dy - dr, dx + dr, dy + dr], fill=TEAL)


def logo(size=800):
    def fn(img, d, s):
        S = size * s
        d.rectangle([0, 0, S, S], fill=PAPER)
        draw_mark(d, S / 2 - S * 0.03, S / 2, S * 0.46)
    return supersampled(size, size, fn)


def watermark(size=150):
    def fn(img, d, s):
        S = size * s
        draw_mark(d, S / 2, S / 2, S * 0.48)
    return supersampled(size, size, fn, bg=(0, 0, 0, 0), mode='RGBA')


# ---------------------------------------------------------------- banner

def skyline(d, x0, x1, base, unit, s=1, soft=False):
    """A row of gabled town houses (generic, not any real building)."""
    walls = [(255, 214, 196), (196, 228, 224), (255, 232, 176), (210, 222, 245), (240, 220, 210)]
    roofs = [CORAL, TEAL, INK2, (232, 140, 90), (90, 120, 170)]
    if soft:   # pale version for behind text
        walls = [tuple(int(c + (247 - c) * 0.55) for c in w) for w in walls]
        roofs = [tuple(int(c + (243 - c) * 0.55) for c in r) for r in roofs]
    x, i = x0, 0
    while x < x1:
        w = unit * (0.9 + 0.35 * ((i * 7) % 3))
        h = unit * (1.3 + 0.4 * ((i * 5) % 4))
        d.rectangle([x, base - h, x + w, base], fill=walls[i % 5])
        d.polygon([(x - unit * 0.04, base - h), (x + w / 2, base - h - unit * 0.62),
                   (x + w + unit * 0.04, base - h)], fill=roofs[i % 5])
        for r in range(int(h / (unit * 0.5)) - 1):
            for c in range(2):
                wx = x + w * (0.2 + c * 0.42)
                wy = base - h + unit * 0.22 + r * unit * 0.5
                if wy + unit * 0.22 < base - unit * 0.1:
                    d.rectangle([wx, wy, wx + w * 0.2, wy + unit * 0.22], fill=WHITE)
        x += w + unit * 0.12
        i += 1


def banner(name, tagline):
    W, H = 2560, 1440

    def fn(img, d, s):
        d.rectangle([0, 0, W * s, H * s], fill=PAPER)
        for cx, cy, r, c in [(300, 300, 380, PAPER2), (2300, 1150, 460, PAPER2), (2250, 250, 220, (250, 226, 214)),
                             (350, 1200, 260, (220, 238, 234))]:
            d.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], fill=c)
        # low, pale town along the bottom of the desktop strip (y 508..931); keeps clear of the text
        skyline(d, 0, 760 * s, 931 * s, 30 * s, soft=True)
        skyline(d, 1980 * s, W * s, 931 * s, 30 * s, soft=True)
        d.rectangle([0, 931 * s, W * s, H * s], fill=(229, 221, 208))
        # everything important inside the mobile-safe area: x 507..2053, y 508..931
        draw_mark(d, 660 * s, 712 * s, 118 * s)
        f1 = font(104 * s, 'Bold', display=True)
        d.text((830 * s, 600 * s), name, font=f1, fill=INK)
        name_w = d.textlength(name, font=f1) / s
        f2 = font(36 * s, 'Medium')
        d.text((834 * s, 730 * s), tagline, font=f2, fill=INK2)
        chip = 'NEW GUIDES EVERY WEEK'
        f3 = font(26 * s)
        tw = d.textlength(chip, font=f3)
        d.rounded_rectangle([834 * s, 796 * s, 834 * s + tw + 52 * s, 844 * s], 24 * s, fill=CORAL)
        d.text((860 * s, 804 * s), chip, font=f3, fill=WHITE)
        # icon cluster to the right of the name, inside the safe area
        ix = max(830 + name_w + 70, 1790)
        icon_passport(d, (ix + 40) * s, 610 * s, 130 * s, cover=TEAL)
        icon_plane(d, (ix + 120) * s, 548 * s, 100 * s)
        icon_coin(d, ix * s, 700 * s, 76 * s)
        icon_check(d, (ix + 140) * s, 700 * s, 56 * s, color=CORAL)
    return supersampled(W, H, fn, scale=2)


# ---------------------------------------------------------------- thumbnail style (video 1)

def thumbnail(big='NO JOB OFFER?', small='Germany Opportunity Card', tag='CHANCENKARTE'):
    W, H = 1280, 720

    def fn(img, d, s):
        d.rectangle([0, 0, W * s, H * s], fill=PAPER)
        d.ellipse([760 * s, -120 * s, 1460 * s, 580 * s], fill=(250, 226, 214))
        d.ellipse([880 * s, 330 * s, 1380 * s, 830 * s], fill=(220, 238, 234))
        skyline(d, 700 * s, W * s, 720 * s, 46 * s)
        icon_passport(d, 860 * s, 150 * s, 300 * s)
        icon_plane(d, 1030 * s, 40 * s, 190 * s)
        icon_check(d, 1070 * s, 330 * s, 120 * s)
        d.rounded_rectangle([60 * s, 70 * s, 470 * s, 128 * s], 29 * s, fill=TEAL)
        d.text((86 * s, 80 * s), tag, font=font(36 * s), fill=WHITE)
        lines = big.split(' ', 1) if len(big) > 10 and ' ' in big else [big]
        size = 132
        while size > 60 and max(d.textlength(ln, font=font(size * s, 'Black', display=True)) for ln in lines) > 760 * s:
            size -= 4
        f = font(size * s, 'Black', display=True)
        y = 170 if len(lines) > 1 else 230
        for line in lines:
            d.text((56 * s, y * s), line, font=f, fill=INK)
            y += size + 8
        d.rounded_rectangle([60 * s, 470 * s, 60 * s + d.textlength(small, font=font(44 * s)) + 60 * s, 540 * s],
                            16 * s, fill=CORAL)
        d.text((90 * s, 480 * s), small, font=font(44 * s), fill=WHITE)
        draw_mark(d, 1200 * s, 650 * s, 46 * s)
    return supersampled(W, H, fn, scale=2)


# ---------------------------------------------------------------- channel page preview

def channel_preview(name, handle, banner_img, logo_img, thumb_img):
    W, H = 1440, 1000
    img = Image.new('RGB', (W, H), (15, 15, 15))
    d = ImageDraw.Draw(img)
    strip = banner_img.crop((0, 508, 2560, 931)).resize((1280, 212), Image.LANCZOS)
    img.paste(strip, (80, 40))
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
    d.text((80, 580), 'Start here: moving to Germany', font=font(28), fill=WHITE)
    titles = [('NO JOB OFFER?', 'Germany Opportunity Card', 'CHANCENKARTE',
               'Germany Without a Job Offer? Chancenkarte Explained Simply'),
              ('BLOCKED ACCOUNT', 'Step by step', 'PROOF OF FUNDS', 'Blocked Account for Germany, Step by Step'),
              ('ANMELDUNG', 'Your first week in Germany', 'REGISTRATION', 'Anmeldung: The Form, Line by Line')]
    for i, (big, small, tag, title) in enumerate(titles):
        th = thumb_img if i == 0 else thumbnail(big, small, tag)
        th = th.resize((400, 225), Image.LANCZOS)
        x = 80 + i * 440
        img.paste(th, (x, 630))
        d.text((x, 870), title[:34] + ('…' if len(title) > 34 else ''), font=font(22, 'SemiBold'), fill=WHITE)
        d.text((x, 904), 'New' if i == 0 else 'Coming soon', font=font(20, 'Medium'), fill=(170, 170, 170))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out', nargs='?', default='.')
    ap.add_argument('--name', default=NAME)
    ap.add_argument('--handle', default='@GermanyDecoded')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    lg = logo()
    lg.save(os.path.join(args.out, 'logo.png'))
    watermark().save(os.path.join(args.out, 'watermark.png'))
    bn = banner(args.name, TAGLINE)
    bn.save(os.path.join(args.out, 'banner.png'))
    th = thumbnail()
    th.save(os.path.join(args.out, 'thumbnail-video1.png'))
    channel_preview(args.name, args.handle, bn, lg, th).save(os.path.join(args.out, 'channel-preview.png'))
    # banner with the safe areas marked, for checking
    chk = bn.copy()
    d = ImageDraw.Draw(chk)
    d.rectangle([0, 508, 2559, 931], outline=(0, 160, 255), width=6)
    d.rectangle([507, 508, 2053, 931], outline=(255, 0, 120), width=6)
    chk.save(os.path.join(args.out, 'banner-safe-areas.png'))
    print('done')


if __name__ == '__main__':
    main()
