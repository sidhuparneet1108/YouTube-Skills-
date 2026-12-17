"""Build the faceless visual video for video 1 from the script.

Renders one frame per subtitle chunk (graphics + captions), then joins them
with ffmpeg. Output: chancenkarte.mp4 (1920x1080, silent track to record a
voiceover on) and chancenkarte.srt (the same timing, as captions).

    python3 make_video.py [out_dir]                       silent, for your own voiceover
    python3 make_video.py out --voice af_heart --models M  with an AI voiceover (Kokoro TTS,
        pip install kokoro-onnx soundfile; model files from
        github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0)
"""
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
WPS = 2.4            # spoken words per second (about 144 a minute)
MIN_CHUNK = 1.8      # seconds a caption stays at least
SECTION_PAUSE = 0.6  # extra seconds at the end of each section

# "Anyway, Moin!" palette: deep sea teal, cream, pretzel gold, tomato red
BG = (4, 58, 56)
PANEL = (12, 78, 74)
WHITE = (246, 236, 214)
MUTED = (150, 190, 180)
GOLD = (244, 184, 72)
RED = (238, 88, 60)
GREEN = (120, 216, 164)

FONT_DIR = '/usr/share/fonts/opentype/inter/'


def font(size, weight='Bold'):
    return ImageFont.truetype(FONT_DIR + f'Inter-{weight}.otf', size)


# ---------------------------------------------------------------- content
# Each section: name, visual kind, and steps. A step is (spoken text, state);
# the state says what the graphic shows while that text is spoken.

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

SECTIONS = [
    ('Opening', 'big', [
        ('Move to Germany without a job offer.', ['Germany without', 'a job offer?']),
        ('Spend up to a year there looking for work.', ['Up to 1 year', 'to find a job in Germany']),
        ('And work part-time while you search to cover your costs.', ['+ part-time work']),
        ("All of that is possible with one card: the Chancenkarte, Germany's Opportunity Card.",
         ['CHANCENKARTE', 'Germany Opportunity Card']),
    ]),
    ('What this video covers', 'list', [
        ('In this video: what the Chancenkarte is, who can apply, how the points work, '
         'how much money you need to show, and how to apply.',
         (['What the Chancenkarte is', 'Who can apply', 'The points table', 'Proof of funds',
           'How to apply'], 4)),
        ('At the end, the mistakes that slow applications down.',
         (['What the Chancenkarte is', 'Who can apply', 'The points table', 'Proof of funds',
           'How to apply', 'Common mistakes'], 5)),
        ('One thing first: this is general information.', 'DISCLAIMER'),
        ('The rules change, so the official links are in the description. Check them before you apply.',
         'DISCLAIMER'),
    ]),
    ('What is the Chancenkarte?', 'facts', [
        ('The Chancenkarte is a job-search visa.', 0),
        ("It lets you go to Germany without a job offer and look for work while you're there.", 0),
        ("It's issued for up to one year.", 1),
        ('And the best part: during that time you can work part-time, up to 20 hours a week.', 2),
        ('You can also do trial work at a company, for up to two weeks per employer.', 3),
        ('The trial has to be aimed at a job that matches your qualification, or at an apprenticeship.', 3),
    ]),
    ('Who can apply?', 'routes', [
        ('There are two routes to the Chancenkarte.', 0),
        ('Route 1: if your degree or vocational qualification is fully recognized in Germany, '
         'you count as a skilled worker. No points needed.', 1),
        ('Route 2 is the one most people take. You need three things.', 2),
        ('First: a university degree, or at least two years of vocational training, '
         'recognized by the government in the country where you earned it.', 3),
        ('Second: language. Either German at A1, or English at B2.', 4),
        ('Third: at least six points on the points table.', 5),
    ]),
    ('The points table', 'table', [
        ("Now the most important part: the points. Let's go row by row.", -1),
        ("If your qualification is partially recognized in Germany: four points. That's the biggest one.", 0),
        ('Work experience: five years in the last seven gets you three points.', 1),
        ('Two years in the last five gets you two.', 2),
        ('German: A2 is one point, B1 is two, B2 or higher is three.', 3),
        ('English at C1 or higher: one point.', 4),
        ('Age: under 35 is two points. Between 35 and 40, one point.', 5),
        ("If you've lived in Germany legally for at least six months in a row in the last five years, "
         'not as a tourist: one point.', 6),
        ('If your qualification is in a shortage occupation: one point.', 7),
        ('And if your partner also meets the requirements for the card: one point.', 8),
    ]),
    ("Example: let's count", 'calc', [
        ("Let's take an example. A software engineer with a bachelor's degree, 29 years old, "
         'three years of IT experience, and German at B1.', 0),
        ('Under 35: two points.', 1),
        ('Three years of experience in the last five: two points.', 2),
        ("German B1: two points. That's six. Eligible.", 3),
        ("Now take the same person with only A1 German. That's four points. Not enough.", 4),
        ("So learning German isn't just about the language. It's points.", 5),
    ]),
    ('Proof of funds', 'list', [
        ('Next, money. You have to show that you can cover a year of living costs in Germany on your own.',
         (['Proof: 1 year of living costs'], 0)),
        ('The most common way is a blocked account, in German a Sperrkonto.',
         (['Proof: 1 year of living costs', 'Option 1: Blocked account (Sperrkonto)'], 1)),
        ("You deposit the full year's amount up front, and in Germany you can withdraw a fixed amount each month.",
         (['Proof: 1 year of living costs', 'Option 1: Blocked account (Sperrkonto)',
           'Monthly amount: make-it-in-germany.com'], 2)),
        ('That monthly amount can change every year, so check the current figure on the official site. '
         'The link is in the description.',
         (['Proof: 1 year of living costs', 'Option 1: Blocked account (Sperrkonto)',
           'Monthly amount: make-it-in-germany.com'], 2)),
        ('Besides a blocked account, there are two other options: someone in Germany signs a '
         'Verpflichtungserklärung, a formal sponsorship letter, for you.',
         (['Proof: 1 year of living costs', 'Option 1: Blocked account (Sperrkonto)',
           'Monthly amount: make-it-in-germany.com', 'Option 2: Sponsorship letter'], 3)),
        ("Or you show a contract for a part-time job you've already lined up.",
         (['Proof: 1 year of living costs', 'Option 1: Blocked account (Sperrkonto)',
           'Monthly amount: make-it-in-germany.com', 'Option 2: Sponsorship letter',
           'Option 3: Part-time job contract'], 4)),
    ]),
    ('Documents', 'checklist', [
        ("The German embassy's official checklist has the full list of documents. The main ones are:", 0),
        ('Your passport. Your degree and transcripts.', 2),
        ("If you're claiming points for partial recognition, the recognition document.", 3),
        ('Your language certificate. Experience letters.', 5),
        ('Proof of funds. Your CV. And health insurance.', 8),
        ('The checklist says exactly what each document needs. Put your file together in the same order, '
         'and your appointment goes a lot more smoothly.', 9),
    ]),
    ('How to apply', 'list', [
        ('You apply through the German embassy or consulate responsible for where you live.',
         (['German embassy or consulate for your area'], 0)),
        ('Open the Opportunity Card section of their website. '
         'It explains the online application and how to book an appointment.',
         (['German embassy or consulate for your area', 'Website: Opportunity Card section',
           'Online application + appointment'], 2)),
        ('Check the fee and the waiting times there too.',
         (['German embassy or consulate for your area', 'Website: Opportunity Card section',
           'Online application + appointment', 'Fee + waiting times: check the website'], 3)),
        ('Appointments can take a while, so get your documents ready early.',
         (['German embassy or consulate for your area', 'Website: Opportunity Card section',
           'Online application + appointment', 'Fee + waiting times: check the website',
           'Get your documents ready early'], 4)),
    ]),
    ('Common mistakes', 'mistakes', [
        ('Now the mistakes people make most often.', -1),
        ('One: counting points without proof. Every point needs a document. '
         'If you claim experience points, you need experience letters.', 0),
        ('Two: assuming your degree is recognized without checking. '
         'Look up your university and degree in the anabin database.', 1),
        ('Three: bringing only the minimum amount of money. '
         'Your first month in Germany is expensive: deposit, furniture, registration.', 2),
        ('Four: trusting agents blindly. The official checklist is free. '
         'If anyone guarantees you a visa, something is wrong.', 3),
    ]),
    ('Summary', 'summary', [
        ('So, in short: up to a year in Germany without a job offer, looking for work, '
         'with up to 20 hours a week of part-time work.', 0),
        ('You need six points, the language requirement, and proof of funds.', 1),
        ('Your next step today: open the points table and count your points.', 2),
    ]),
    ('Your points?', 'big', [
        ('How many points do you have? Tell me in the comments, along with any questions.',
         ['How many points', 'do you have?', 'Tell me in the comments']),
        ('In the next video: the blocked account, step by step. Which provider, and how to open one.',
         ['Next video:', 'The blocked account, step by step']),
    ]),
]

# ---------------------------------------------------------------- drawing helpers


def text_w(d, s, f):
    return d.textlength(s, font=f)


def wrap(d, s, f, maxw):
    lines, cur = [], ''
    for word in s.split():
        t = (cur + ' ' + word).strip()
        if text_w(d, t, f) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def centered(d, y, s, f, fill):
    d.text(((W - text_w(d, s, f)) / 2, y), s, font=f, fill=fill)


def base(section):
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    for i, c in enumerate([(0, 0, 0), RED, GOLD]):           # German flag stripe
        d.rectangle([0, i * 6, W, i * 6 + 6], fill=c)
    d.text((80, 50), 'CHANCENKARTE GUIDE', font=font(26), fill=GOLD)
    d.text((80, 84), section, font=font(40), fill=WHITE)
    return img, d


def caption(d, s):
    f = font(42, 'SemiBold')
    lines = wrap(d, s, f, W - 360)
    lh = 56
    top = H - 60 - lh * len(lines) - 30
    d.rounded_rectangle([140, top, W - 140, H - 50], 22, fill=(0, 0, 0))
    for i, ln in enumerate(lines):
        centered(d, top + 18 + i * lh, ln, f, WHITE)


def panel(d, box):
    d.rounded_rectangle(box, 26, fill=PANEL)


# ---------------------------------------------------------------- visuals

def v_big(d, lines):
    sizes = [110, 64, 56]
    y = 300 if len(lines) > 1 else 360
    for i, s in enumerate(lines):
        f = font(sizes[min(i, 2)])
        centered(d, y, s, f, GOLD if i == 0 else WHITE)
        y += sizes[min(i, 2)] + 40


def v_list(d, state):
    if state == 'DISCLAIMER':
        panel(d, [260, 230, W - 260, 680])
        centered(d, 290, 'General information', font(64), GOLD)
        centered(d, 400, 'Not legal or visa advice', font(48, 'Medium'), WHITE)
        centered(d, 480, 'Official links: in the description', font(48, 'Medium'), WHITE)
        centered(d, 560, 'Rules can change', font(48, 'Medium'), MUTED)
        return
    items, cur = state
    y = 200
    for i, s in enumerate(items):
        on = i == cur
        panel(d, [200, y, W - 200, y + 92])
        d.ellipse([235, y + 28, 271, y + 64], fill=GOLD if on else MUTED)
        d.text((300, y + 20), s, font=font(46, 'Bold' if on else 'Medium'), fill=WHITE if on else MUTED)
        y += 110


def v_facts(d, k):
    cards = [('Job-search visa', 'No job offer needed'), ('Up to 1 year', 'Look for work in Germany'),
             ('20 hours / week', 'Part-time work allowed'), ('Up to 2 weeks', 'Trial work, per employer')]
    cw, ch = 760, 250
    for i, (a, b) in enumerate(cards):
        x = 160 + (i % 2) * (cw + 80)
        y = 190 + (i // 2) * (ch + 50)
        on = i <= k
        panel(d, [x, y, x + cw, y + ch])
        if on:
            d.rounded_rectangle([x, y, x + 14, y + ch], 7, fill=GOLD)
        d.text((x + 50, y + 60), a, font=font(64), fill=GOLD if i == k else (WHITE if on else (60, 72, 96)))
        d.text((x + 50, y + 150), b, font=font(38, 'Medium'), fill=WHITE if on else (60, 72, 96))


def v_routes(d, k):
    # Route 1 left, Route 2 right with three requirements
    def dim(on):
        return WHITE if on else (60, 72, 96)
    panel(d, [160, 190, 860, 720])
    d.text((210, 230), 'ROUTE 1', font=font(40), fill=GOLD if k == 1 else dim(k >= 1))
    for i, s in enumerate(['Qualification', 'fully recognized', 'in Germany', '', '= No points needed']):
        d.text((210, 320 + i * 70), s, font=font(46, 'Medium'), fill=dim(k >= 1))
    panel(d, [940, 190, 1760, 720])
    d.text((990, 230), 'ROUTE 2  (most people)', font=font(40), fill=GOLD if k >= 2 else dim(False))
    reqs = ['Degree / 2-yr vocational', '(recognized where earned)', 'German A1  or  English B2', 'Min. 6 points']
    rows = [(3, reqs[0]), (3, reqs[1]), (4, reqs[2]), (5, reqs[3])]
    for i, (need, s) in enumerate(rows):
        f = font(46, 'Bold' if need == k else 'Medium')
        d.text((990, 320 + i * 90), s, font=f, fill=GOLD if need == k else dim(k >= need))


def v_table(d, k):
    y = 160
    d.text((200, y), 'How you get them', font=font(30), fill=MUTED)
    d.text((1560, y), 'Points', font=font(30), fill=MUTED)
    y += 50
    for i, (a, p) in enumerate(POINTS):
        on = i == k
        if on:
            d.rounded_rectangle([170, y - 6, W - 170, y + 58], 14, fill=(52, 44, 10))
        d.text((200, y), a, font=font(38, 'Bold' if on else 'Medium'), fill=WHITE if (on or k < 0) else MUTED)
        d.text((1560, y), p, font=font(40), fill=GOLD if (on or k < 0) else MUTED)
        y += 64
    d.text((200, y + 10), 'Minimum: 6 points', font=font(44), fill=GREEN)


def v_calc(d, k):
    panel(d, [260, 180, W - 260, 790])
    d.text((320, 220), 'Bachelor\'s  ·  29 years old  ·  3 years IT  ·  German B1', font=font(42), fill=WHITE)
    rows = [('Under 35', 2), ('2+ years experience (last 5 years)', 2), ('German B1', 2)]
    y = 330
    for i, (a, p) in enumerate(rows):
        on = k >= i + 1
        col = WHITE if on else (60, 72, 96)
        d.text((320, y), a, font=font(46, 'Medium'), fill=col)
        d.text((1480, y), f'+{p}', font=font(50), fill=GOLD if on else col)
        y += 90
    d.line([320, y, W - 320, y], fill=MUTED, width=3)
    if k >= 4:
        d.text((320, y + 30), 'Only German A1? Total', font=font(52), fill=WHITE)
        d.text((1400, y + 30), '4  ✗', font=font(60), fill=RED)
        if k >= 5:
            d.text((320, y + 120), 'German B1 = +2 points', font=font(48), fill=GOLD)
    elif k >= 3:
        d.text((320, y + 30), 'Total', font=font(56), fill=WHITE)
        d.text((1400, y + 30), '6  ✓', font=font(60), fill=GREEN)


def v_checklist(d, k):
    docs = ['Official embassy checklist', 'Passport', 'Degree + transcripts', 'Recognition document',
            'Language certificate', 'Experience letters', 'Proof of funds', 'CV', 'Health insurance']
    for i, s in enumerate(docs):
        col, row = i // 5, i % 5
        x, y = 200 + col * 800, 190 + row * 105
        on = i <= k
        box = [x, y + 8, x + 52, y + 60]
        d.rounded_rectangle(box, 10, outline=GOLD if on else MUTED, width=4)
        if on and (i > 0 or k >= 9):
            d.line([x + 12, y + 34, x + 24, y + 48, x + 42, y + 18], fill=GOLD, width=7)
        d.text((x + 80, y + 6), s, font=font(46, 'Bold' if on else 'Medium'), fill=WHITE if on else MUTED)
    if k >= 9:
        d.text((200, 730), 'Full checklist: link in description', font=font(40), fill=GOLD)


def v_mistakes(d, k):
    items = [('Counting points without proof', 'Every point needs a document'),
             ('Not checking degree recognition', 'Check it on anabin.kmk.org'),
             ('Bringing only the minimum money', 'The first month is expensive'),
             ('Trusting agents blindly', 'Nobody can guarantee you a visa')]
    y = 180
    for i, (a, b) in enumerate(items):
        on = i == k
        seen = i <= k
        panel(d, [200, y, W - 200, y + 135])
        d.text((240, y + 22), f'{i + 1}', font=font(76), fill=RED if seen else (60, 72, 96))
        d.text((340, y + 18), a, font=font(48, 'Bold' if on else 'Medium'), fill=WHITE if seen else (60, 72, 96))
        d.text((340, y + 80), b, font=font(34, 'Medium'), fill=GOLD if on else (MUTED if seen else (60, 72, 96)))
        y += 150


def v_summary(d, k):
    rows = [('1 year', 'in Germany to find a job, no offer needed'), ('6 points', '+ language + proof of funds'),
            ('Step 1', 'Count your points')]
    y = 230
    for i, (a, b) in enumerate(rows):
        on = i <= k
        d.text((260, y), a, font=font(84), fill=GOLD if on else (60, 72, 96))
        d.text((720, y + 24), b, font=font(50, 'Medium'), fill=WHITE if on else (60, 72, 96))
        y += 170


VISUALS = {'big': v_big, 'list': v_list, 'facts': v_facts, 'routes': v_routes, 'table': v_table,
           'calc': v_calc, 'checklist': v_checklist, 'mistakes': v_mistakes, 'summary': v_summary}

# ---------------------------------------------------------------- build


def chunks(text, maxw=14):
    """Split spoken text into caption-sized pieces on sentence and comma breaks."""
    out = []
    for sent in re.split(r'(?<=[.?!])\s+', text):
        words = sent.split()
        while len(words) > maxw:
            cut = maxw
            for j in range(maxw, 5, -1):          # prefer a comma or colon break
                if words[j - 1].endswith((',', ':')):
                    cut = j
                    break
            out.append(' '.join(words[:cut]))
            words = words[cut:]
        if words:
            out.append(' '.join(words))
    return out


def stamp(t):
    ms = int(round(t * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


# ---------------------------------------------------------------- voiceover (optional)

# German words an English voice would mangle, given as phonemes instead.
GERMAN = {
    'Chancenkarte': 'ʃˈɑːnsənkˌɑːɹtə',
    'Sperrkonto': 'ʃpˈɛɹkˌɔntoː',
    'Verpflichtungserklärung': 'fɛɹpflˈɪçtʊŋsɛɹklˌɛːɹʊŋ',
    'anabin': 'ˈɑːnɑbiːn',
    'Moin': 'mˈɔɪn',
}


class Voice:
    """Kokoro TTS (https://github.com/thewh1teagle/kokoro-onnx), run locally."""

    def __init__(self, voice, models, speed):
        from kokoro_onnx import Kokoro
        self.k = Kokoro(os.path.join(models, 'kokoro-v1.0.onnx'), os.path.join(models, 'voices-v1.0.bin'))
        self.voice, self.speed = voice, speed

    def phonemes(self, text):
        parts = re.split('(' + '|'.join(GERMAN) + ')', text)
        out = []
        for part in parts:
            if part in GERMAN:
                out.append(GERMAN[part])
            elif part.strip():
                out.append(self.k.tokenizer.phonemize(part, 'en-us'))
        return ' '.join(o.strip() for o in out)

    def say(self, text):
        audio, sr = self.k.create(self.phonemes(text), voice=self.voice, speed=self.speed,
                                  lang='en-us', is_phonemes=True)
        return audio, sr


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('out', nargs='?', default='.')
    ap.add_argument('--voice', help='Kokoro voice, e.g. af_heart or am_michael (omit for a silent video)')
    ap.add_argument('--models', default='.', help='folder with kokoro-v1.0.onnx and voices-v1.0.bin')
    ap.add_argument('--speed', type=float, default=1.0)
    args = ap.parse_args()
    out = args.out
    frames = os.path.join(out, 'frames')
    os.makedirs(frames, exist_ok=True)
    voice = Voice(args.voice, args.models, args.speed) if args.voice else None
    STEP_GAP, SAMPLE_RATE = 0.35, 24000
    concat, srt, chapters, track = [], [], [], []
    t, n = 0.0, 0
    for name, kind, steps in SECTIONS:
        chapters.append((t, name))
        for si, (spoken, state) in enumerate(steps):
            pieces = chunks(spoken)
            last_step = si == len(steps) - 1
            if voice:
                import numpy as np
                audio, sr = voice.say(spoken)
                assert sr == SAMPLE_RATE, sr
                gap = STEP_GAP + (SECTION_PAUSE if last_step else 0)
                track.append(audio)
                track.append(np.zeros(int(gap * sr), dtype=audio.dtype))
                step_len = len(audio) / sr + gap
                words = [len(pc.split()) for pc in pieces]
                durs = [step_len * w / sum(words) for w in words]
            else:
                durs = [max(MIN_CHUNK, len(pc.split()) / WPS) for pc in pieces]
                if last_step:
                    durs[-1] += SECTION_PAUSE
            for piece, dur in zip(pieces, durs):
                img, d = base(name)
                VISUALS[kind](d, state)
                caption(d, piece)
                path = os.path.join(frames, f'{n:04d}.png')
                img.save(path)
                concat.append(f"file '{os.path.abspath(path)}'\nduration {dur:.3f}")
                srt.append(f'{len(srt) + 1}\n{stamp(t)} --> {stamp(t + dur)}\n{piece}\n')
                t += dur
                n += 1
    concat.append(f"file '{os.path.abspath(path)}'")   # concat demuxer needs the last frame twice
    lst = os.path.join(out, 'frames.txt')
    open(lst, 'w').write('\n'.join(concat) + '\n')
    open(os.path.join(out, 'chancenkarte.srt'), 'w').write('\n'.join(srt))
    mp4 = os.path.join(out, 'chancenkarte.mp4')
    if voice:
        import numpy as np
        import soundfile as sf
        wav = os.path.join(out, 'voiceover.wav')
        sf.write(wav, np.concatenate(track), SAMPLE_RATE)
        audio_in = ['-i', wav]
        audio_filter = ['-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '48000']
    else:
        audio_in = ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']
        audio_filter = []
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, *audio_in,
                    '-vf', 'fps=30,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20',
                    *audio_filter, '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', mp4],
                   check=True)
    print(f'{n} frames, {t:.1f} s -> {mp4}')
    print('Chapters:')
    for ct, name in chapters:
        s = int(ct)
        print(f'{s // 60}:{s % 60:02d} {name}')


if __name__ == '__main__':
    main()
