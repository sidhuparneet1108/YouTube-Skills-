# Video 1: Chancenkarte complete guide

| File | What it is |
|---|---|
| `script.md` | Three openings plus the full English voiceover, with on-screen notes in [brackets] |
| `titles.txt` | Ten checked titles (ranking below) |
| `description.txt` | Description, chapters and hashtags, ready to paste (re-time the chapters after editing) |
| `tags.txt` | Tags, ready to paste |
| `chancenkarte.mp4` / `.srt` | The visual video (6:12, silent, for your voiceover) and its captions |
| `make_video.py` | Builds the visual video (graphics + captions, silent) and the .srt captions: `python3 make_video.py out/` |

## 1. Before recording: fact check (must do)
Open both official pages and confirm every line marked [CHECK] in `script.md`,
plus the points table:
- https://www.make-it-in-germany.com/en/visa-recognition/opportunity-card/job-search
- https://india.diplo.de/resource/blob/2659808/3fbe57502564adba176c78a46a9633fd/chancenkarte-opportunity-card-data.pdf

The video doesn't state the monthly blocked-account amount or the visa fee:
it sends viewers to the official sites, so nothing goes out of date. If a
rule in the points table has changed, edit `make_video.py` and rebuild.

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

## 4. The visual video
`make_video.py` builds a 6:12, 1920x1080 video with every graphic from the
script (key facts, the two routes, the points table, the example, the
checklist, mistakes and summary) and captions timed at about 145 words a
minute. It has a silent audio track: record your voiceover on top of it.

To finish it (CapCut, iMovie or LumaFusion on iPad all work):
1. Play the video and read the captions aloud, or read `script.md`, recording your voice.
2. Drop the video and your voice recording into the editor and line them up.
   Stretch or trim graphics where your pace differs from the captions.
3. Optional: add the screen recordings and B-roll from the list below over the graphics.
4. Keep the burned-in captions, or export without them by rebuilding and
   uploading `chancenkarte.srt` as captions instead.
5. Update the chapter times in the description if your final edit runs longer or shorter.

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

## 7. Upload checklist
- [ ] Fact check done against the official pages; script, video and description match
- [ ] Chapters re-timed to the edited video
- [ ] Title 1 set, titles 2 and 3 added in Test & compare where Studio offers it
- [ ] Three thumbnails in Test & compare
- [ ] Audience: **not** made for kids
- [ ] Set to Private first, check everything, then publish
