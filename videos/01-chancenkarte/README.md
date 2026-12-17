# Video 1: Chancenkarte complete guide

| File | What it is |
|---|---|
| `script.md` | Three openings plus the full English voiceover, with on-screen notes in [brackets] |
| `titles.txt` | Ten checked titles (ranking below) |
| `description.txt` | Description, chapters and hashtags, ready to paste (re-time the chapters after editing) |
| `tags.txt` | Tags, ready to paste |
| `chancenkarte.mp4` / `.srt` | The finished animated video (5:45, AI voiceover, music) in the "Anyway, Moin!" style, and its captions |
| `pinned-comment.txt` | Comment to post and pin right after publishing |
| `facts.md` | Every claim in the video with its official source |
| `CREDITS.md` | Where every element comes from, and its license: your proof if a claim ever appears |
| `animate.py` | Builds the animated video: `python3 animate.py out --models <kokoro model folder>` |
| `make_video.py` | The script text, graphics and voice that `animate.py` uses; on its own it builds a simple silent version |

## 1. Before publishing: fact check (must do)
`facts.md` lists every claim and its official source. Open these two pages
and compare them with the points table once more:
- https://www.make-it-in-germany.com/en/visa-recognition/opportunity-card/job-search
- https://india.diplo.de/resource/blob/2659808/3fbe57502564adba176c78a46a9633fd/chancenkarte-opportunity-card-data.pdf

The video doesn't state the monthly blocked-account amount or the visa fee:
it sends viewers to the official sites, so nothing goes out of date. If a
rule has changed, edit `make_video.py` (SECTIONS / POINTS) and rebuild with `animate.py`.

## 2. Titles: top three for Test & compare
1. **Germany Without a Job Offer? Chancenkarte Explained Simply**: matches the opening, answers the biggest question
2. **Chancenkarte Points Explained: Do You Have 6 Points?**: makes the viewer check themselves, good for comments
3. **How the Germany Opportunity Card Actually Works**: for people who search for the English name

## 3. Thumbnails: three ideas to test
No faces needed. Use big text, four words at most.
- **A:** German passport-style visa sticker or a German flag, big text **"NO JOB OFFER?"**
- **B:** The points table with a red circle on "6", text **"6 POINTS = GERMANY"**
- **C:** Brandenburg Gate with a calendar graphic, text **"1 YEAR IN GERMANY"**

Once the video is edited, run `/yt-thumb` on the video file to make them from real frames at 1280x720.

## 4. The video
`chancenkarte.mp4`: 5:45, 1920x1080, 30 fps, ready to upload.
- **Motion:** sections slide in, list items and cards animate in, the
  highlight bar moves down the points table, the example total counts up
  (and down for A1), ticks draw themselves, and the background drifts slowly.
- **Captions:** burned in, lighting up word by word as they're spoken.
- **Extras:** a progress bar with chapter marks, and on-screen sources with
  "checked Dec 2026".
- **End card:** 10 seconds with space for YouTube end-screen elements and the disclaimers.
- **Sound:** AI voiceover (Kokoro, `af_heart`, speed 0.92) with German
  pronunciation of German terms. Generated background music sits about 20 dB
  under the voice and ducks while it talks, with a soft whoosh at each new
  section. Overall loudness is -15 LUFS, YouTube's normal level.

Rebuild after any change:

```bash
pip install kokoro-onnx soundfile
# model files: https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0
python3 animate.py out --voice af_heart --speed 0.92 --models <folder with the model files>
python3 animate.py out --preview 20 --models <...>   # first 20 seconds only, to check quickly
```

Other voices: `am_michael`, `am_adam` (US male), `bf_emma` (UK female),
`bm_george` (UK male).

## 5. What to record (faceless, optional extra footage)
- **Screen recordings:** the make-it-in-germany.com Opportunity Card page, the points table, the embassy checklist PDF, and the anabin site.
- **B-roll:** a German street, a train station, documents on a desk, hands filling in a form. Keep recognizable people out of the shot.
- **Voice:** record in a quiet room with soft furnishings, phone close to your mouth. Read section by section and re-record any line you stumble on.

## 6. Shorts from this video
Cut them with `/yt-shorts` once the video is done:
1. "Germany without a job offer?": the opening plus the 1-year and part-time facts
2. "Count your Chancenkarte points in 30 seconds": the example
3. "Germany gives you 2 points just for B1 German"
4. "4 mistakes that slow down your Chancenkarte"
5. "Never trust an agent who guarantees you a visa"

## 7. Upload settings (YouTube Studio)
| Setting | Choose | Why |
|---|---|---|
| Visibility | **Private** first, then Public after a full watch | Catch mistakes before anyone sees them |
| Audience | **No, it's not made for kids** | Kids' settings switch off comments and most ads |
| Altered or synthetic content | **Yes** | The voice is AI. Disclosure is often not required for narration, but saying yes is the safe choice and only adds a small label |
| Paid promotion | No | No sponsor in this video |
| Category | Education | |
| Video language / caption language | English | |
| Subtitles | Upload `chancenkarte.srt` as English captions | Helps search and accessibility (captions are also burned in) |
| Comments | On, with "Hold potentially inappropriate comments for review" | Keeps scam and agent spam out of your comments |
| License | Standard YouTube License | |
| End screen | Add "Best for viewer" video + Subscribe in the last 10 seconds | The end card leaves space for them |

## 8. After publishing
- Post `pinned-comment.txt` and pin it.
- Delete comments from "agents" offering guaranteed visas or asking people to message them. They are often scams, and your channel shouldn't send viewers to them.
- Answer general questions in comments, but don't give paid or one-to-one visa advice: in Germany that can count as a regulated legal service.
- If the rules change, update the description right away and pin a correction comment, then make an updated video.

## 9. Channel-level protection (once it earns money)
- Add an Impressum (name plus an address where you can be reached; a paid address service keeps your home private) in the channel's About section or on a linked page.
- Register a Gewerbe and tell the Finanzamt when income starts.
- Label affiliate links ("Affiliate link / Werbung").

## 10. Upload checklist
- [ ] Facts compared with the official pages (`facts.md`)
- [ ] Watched the whole video once: pronunciation, captions, graphics, sound
- [ ] Title 1 set, titles 2 and 3 in Test & compare where Studio offers it
- [ ] Thumbnails in Test & compare
- [ ] Settings from section 7
- [ ] Published, `pinned-comment.txt` posted and pinned
