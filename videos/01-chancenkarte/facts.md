# Fact check: every claim in video 1

Checked in December 2026 against official sources (Make it in Germany is the
German government's official portal for skilled workers; diplo.de and
auswaertiges-amt.de are the Federal Foreign Office).

How it was checked: through searches limited to the official websites below.
The pages themselves could not be opened from the build machine, so **read the
pages once yourself before publishing**, and again whenever you re-upload or
update the video.

Main sources:
- [MiG-1] https://www.make-it-in-germany.com/en/visa-recognition/opportunity-card/job-search
- [MiG-2] https://www.make-it-in-germany.com/en/visa-recognition/opportunity-card
- [MiG-3] https://www.make-it-in-germany.com/en/visa-recognition/opportunity-card/questions-answers
- [EMB] https://india.diplo.de/resource/blob/2659808/3fbe57502564adba176c78a46a9633fd/chancenkarte-opportunity-card-data.pdf (German Embassy India checklist)
- [VHB] Auswärtiges Amt, Visumhandbuch (visa handbook): https://www.auswaertiges-amt.de/resource/blob/207816/e025d7a51aa0e20f5567c6f7478c8fd6/visumhandbuch-data.pdf
- [ANA] https://anabin.kmk.org (degree recognition database)

| # | Claim in the video | Source | Status |
|---|---|---|---|
| 1 | Job-search visa, no job offer needed | MiG-1, MiG-2 | Confirmed |
| 2 | Issued for up to one year | MiG-1 ("issued for a maximum of one year") | Confirmed |
| 3 | Part-time work up to 20 hours a week | MiG-1, VHB | Confirmed |
| 4 | Trial work up to 2 weeks per employer, aimed at qualified work or vocational training | MiG-1, EMB | Confirmed |
| 5 | Route 1: fully recognized qualification, no points needed | MiG-1 | Confirmed |
| 6 | Route 2: degree or 2+ years vocational training recognized in the country where obtained, plus German A1 or English B2 | MiG-1 | Confirmed |
| 7 | Minimum 6 points | MiG-1 | Confirmed |
| 8 | Partial recognition: 4 points | MiG-1 | Confirmed |
| 9 | Experience: 5 of last 7 years = 3; 2 of last 5 years = 2 | MiG-1 | Confirmed |
| 10 | German A2 = 1, B1 = 2, B2+ = 3 | MiG-1 | Confirmed |
| 11 | English C1+ = 1 | MiG-1 | Confirmed |
| 12 | Under 35 = 2, 35 to 40 = 1 | MiG-1 | Confirmed |
| 13 | 6+ continuous months of legal stay in last 5 years, not tourism = 1 | MiG-1 ("at least six continuous months"; tourism and visits don't count) | Confirmed, wording fixed to "in a row" |
| 14 | Qualification in a shortage occupation = 1 | MiG-1 | Confirmed, wording fixed from "profession on the shortage list" |
| 15 | Partner who also meets the requirements = 1 | MiG-1 | Confirmed, "apply together" removed (not stated) |
| 16 | Proof of funds: blocked account, formal obligation letter (Verpflichtungserklärung), or part-time job (max 20 h) contract | MiG-1, MiG-3 | Confirmed |
| 17 | Monthly amount changes, check the official site | MiG-3 (states €1,091 net a month "valid for 2026") | Confirmed; the video deliberately doesn't state the amount |
| 18 | Documents: passport, degree, recognition document, language certificate, experience letters, proof of funds, CV, health insurance | EMB | Confirmed (check the current checklist for the exact list) |
| 19 | Apply via the German embassy or consulate for your area, online application and appointment | EMB, Federal Foreign Office online application page | Confirmed |
| 20 | Check degree recognition in anabin | ANA | Confirmed |
| 21 | Example: B.Tech, 29, 3 years IT, German B1 = 2 + 2 + 2 = 6 points | Arithmetic from rows 9, 10, 12 (assumes the basic Route 2 requirements are met) | Correct |
| 22 | Same person with A1 German = 4 points | Rows 9 and 12 only | Correct |
| 23 | "Nobody can guarantee you a visa" | The decision is always the authority's | Correct |

If any official page changes:
1. Fix the line in `make_video.py` (SECTIONS or POINTS) and `script.md`.
2. Rebuild with `animate.py`.
3. Replace the video file in Studio if possible, or upload a corrected version and pin a comment pointing to it.
