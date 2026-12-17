# Channel brand: Germany Decoded

![Channel preview](channel-preview.png)

## Name
**Germany Decoded**: serious, adult and memorable. "Decoded" promises exactly
what the channel does: German rules made simple.

- Handle: **@GermanyDecoded** (backup: @GermanyDecodedHQ, @DecodedGermany)
- Tagline: *Visas, jobs and life in Germany, explained step by step*
- Alternatives considered: **Next Stop Germany** (friendly, travel feel), **Germany Unlocked** (energetic).

Before you set it, search YouTube and Instagram for "Germany Decoded" to make
sure no active channel uses it, and check that the handle is free when you
claim it in Studio. If it's taken, change `--name` / `--handle` and run
`python3 brand.py out` to rebuild every file.

## Files and where they go
| File | Size | Where in YouTube Studio |
|---|---|---|
| `logo.png` | 800x800 | Customization > Branding > Picture (shown as a circle) |
| `banner.png` | 2560x1440 | Customization > Branding > Banner image. Text and logo sit in the 1546x423 area every device shows (see `banner-safe-areas` when rebuilding) |
| `watermark.png` | 150x150, transparent | Customization > Branding > Video watermark, "entire video" |
| `thumbnail-video1.png` | 1280x720 | Thumbnail for video 1 (thumbnail style for the whole channel) |

## About section (paste into Customization > Basic info > Description)
```
Moving to Germany? Germany Decoded explains visas, jobs, studies and everyday
life in Germany, step by step and in plain English.

Every video is researched from official sources, which are linked in the
description, so you can check everything yourself.

New guides every week.

This channel shares general information, not legal or immigration advice, and
is not affiliated with the German government or any embassy.
```

## Look
| Role | Color | Hex |
|---|---|---|
| Background (paper) | warm off-white | #F7F3EC |
| Text, logo (ink) | deep blue | #14213D |
| Main accent (coral) | | #FF6B4A |
| Second accent (teal) | | #1FA39A |
| Highlights, money (sun) | | #FFC145 |

- Font: Inter (headings Inter Display Bold/Black). Free for commercial use (SIL OFL).
- Illustrations: flat shapes drawn in `brand.py`: passport, plane, document,
  check, coin, calendar, map pin, house, train, briefcase, chat bubble, and a
  row of generic town houses. No real buildings, no flags, no eagle, no
  government colors, so nothing looks official.
- Thumbnails: big ink headline (four words at most), a teal topic tag, a coral
  sub-line, an illustration on the right, and the logo in the corner.

## Channel layout
- **Home:** the trailer, or your best video, as the featured video, then a "Start here: moving to Germany" shelf.
- **Playlists:**
  1. Visas & permits
  2. Jobs & Ausbildung
  3. First weeks in Germany (Anmeldung, bank, SIM, insurance)
  4. Money & taxes
  5. Shorts: 60-second answers
- **Links:** none to agents or consultants. Later, add your Impressum page here.

Everything here was drawn in code for this channel, so it's all yours to use.
