---
name: eenadu-epaper-reader
description: Read Eenadu e-paper editions page-by-page and extract insights, especially APEPDCL power-cut/shutdown notices (feeder, timings, affected areas). Use when the user asks to check yesterday's paper, verify a published power-cut notice, or summarize what an Eenadu district edition contains.
origin: user-session-apepdcl-outage-check
tools: Read, Write, Edit, Bash
---

# Eenadu ePaper Reader

Download an Eenadu district edition's full-resolution pages and extract insights from them, with a specialty in finding and verifying **power-cut notices** (English only in this file — never Telugu script).

## 0. Latest-news rule (MANDATORY)

- NEVER use `webfetch` / `websearch` for Eenadu news. When the user asks
  "check eenadu news", "latest", or "today", ALWAYS run the full
  devtools + page-image flow below for the latest available date +
  district edition (default: today in IST, `eid 22` Visakhapatnam unless
  user names another district).
- Reason: `eenadu.net` headlines ≠ epaper edition content; only page
  images carry power notices and district pages.
- NEVER output Telugu script. Translate/transliterate everything to
  English (user's language). Headlines: English translation first,
  Telugu transliteration in brackets only if needed — no Telugu
  characters.

## 1. Open the edition

Verified 30 Sep 2026 flow (use this, not the old US-date direct URL):

1. `new_page` → `https://epaper.eenadu.net/`
2. `evaluate_script`: click all `span.show_more` to expand regions, then
   read `div.ep_ed_img[eid]` tiles (`eid` + `edate` + `img[src*=cloudfront]`).
   Known 30 Sep 2026: `eid 22` = VSC/VISAKHAPATNAM,
   `.../2026/09/30/VSC/5_01/649c95ca_01_mr.jpg`.
3. Click the district tile `div.ep_ed_img[eid=22]` → lands on
   `/login/login` (register wall). Click "Skip registration"
   (`span.forgot_pwd`, `onclick location.href='/Home/IndexF'`) via
   `evaluate_script`. This lands on
   `https://epaper.eenadu.net/Home/Index?date=DD/MM/YYYY&eid=22&pid=<PID>`
   (note DD/MM/YYYY here, e.g. `date=30/09/2026`).
4. `GetAllpages?editionid=22&editiondate=DD/MM/YYYY&IsMag=0` (DD/MM/YYYY)
   now returns the page list. US-format `MM/DD/YYYY` returns `[]` —
   do NOT use it.

Legacy direct pattern (only after guest session exists):

```
https://epaper.eenadu.net/Home/Index?date=DD/MM/YYYY&eid=<EDITION_ID>
```

Use the `chrome-devtools` `new_page` + `take_snapshot` /
`evaluate_script` tools to drive the viewer (it is JS-rendered; plain
`webfetch` only returns the shell).

## 2. Get full-resolution page images

`GetAllpages` returns per page: `HighResolution` (`..._mr.jpg`),
`LowResolution` (`..._tn.jpg`), `XHighResolution` (`..._hr.jpg`
with a longer hash, e.g. `649c95ca820fdd4d_01_hr.jpg`).
Download `XHighResolution` — it is the best quality (~650-750KB,
2581x4026px on 30 Sep 2026 VSC).

```bash
mkdir -p eenadu && cd eenadu
curl -sL --max-time 90 "<XHighResolution_URL>" -o "pg01_hr.jpg"
```

Do NOT guess hashes across pages — take each page's own URLs from
`GetAllpages`. Do NOT fetch the `.xml` `FileName` from the CDN
(`AccessDenied`).

LIMITATION (30 Sep 2026 VSC): `_hr.jpg` carries headlines + photos
only; body copy is blank white boxes (text is NOT burned into the
image). Crop-zoom does not recover it. Report headlines/photos from
images, and state this limit instead of inventing body text.

## 3. Read and extract insights (NO LEFTOVERS — MANDATORY)

1. Download EVERY page from `GetAllpages` first (typically 7). Verify
   with `ls -lh` — count must match page list. Missing file = re-download.
2. Read EVERY full page with `Read`, one by one, in order 01..NN.
   Never just front page or a sample. Only summarize after the last
   page is read.
3. Then PIL-crop EVERY page for body text (2 bands per page:
   upper-body 30-55% + lower-body 55-85% of height, left 45% width,
   upscale 2x) and Read ALL crops:

```bash
python3 -c "
from PIL import Image
pages = ['pg01_hr.jpg','pg02_hr.jpg','pg03_hr.jpg','pg04_hr.jpg','pg05_hr.jpg','pg06_hr.jpg','pg07_hr.jpg']
for i,fn in enumerate(pages,1):
    im = Image.open(fn); w,h = im.size
    for k,(y0,y1) in enumerate([(0.30,0.55),(0.55,0.85)],1):
        c = im.crop((0, int(h*y0), int(w*0.45), int(h*y1)))
        c = c.resize((c.width*2, c.height*2))
        c.save(f'pg{i:02d}_body{k}.jpg', quality=92)"
```

4. Report per page in English only (no Telugu script): translated
   headlines + photo subjects + English notices verbatim. If a crop is
   blank white, say so — never invent body text.
5. Self-check before answering: `full pages read == crops read ==
   GetAllpages count`. If not, state exactly which pages are missing
   and finish them first.

Scan for:

**Power-cut notices (priority — keywords in transliteration, never Telugu script):**
- Headings (transliterated): "nedu vidyut sarafara nilipiveta",
  "nedu vidyut undani prantalu", "nedu vidyut sarafaraki antarayam"
- For each notice record: dateline (e.g. Madhurawada, Newstoday),
  feeder/substation (e.g. Maddilapalem 11kV feeder, Marikavalasa
  substation), reason (repairs/maintenance), day + time window
  (e.g. Monday 10 AM to 2 PM), Zone + officer
  (e.g. Zone-1 EE Prasad), and the full affected-areas list.
- Small text: crop with PIL and upscale 2x before reading:

```bash
python3 -c "
from PIL import Image
im = Image.open('pg05.jpg'); w,h = im.size
c = im.crop((0, int(h*0.55), int(w*0.20), int(h*0.76)))
c = c.resize((c.width*2, c.height*2)); c.save('pg05_notice.jpg')"
```

**General insights:** front-page lead stories, district/city page
highlights, classifieds of interest — summarize in the user's language.

## 4. Verify a claimed notice (APEPDCL workflow)

When someone claims "shutdown notice was published yesterday":

1. Download ALL pages of that date + district edition (typically 7).
2. Read each; list every power notice found with area names.
3. Verdict:
   - If user's area/feeder is named → notice valid; note the
     announced window vs actual outage duration (APERC limit for
     city line breakdowns is 6 hrs).
   - If not named anywhere → unannounced breakdown; this supports an
     APEPDCL complaint (`customersComplaintRegister`) and CGRF
     escalation. Cross-check live status on OMS
     (`oms.apeasternpower.com` → 11KV Feeder Interruptions → Circle →
     Division → Sub-division → Section) for breakdown vs planned proof.
4. Optionally publish crops for manual verification: upload to a temp
   file host and open via `chrome-devtools` `new_page` (the local
   `browser.preview` needs a connected desktop app).

## 5. HTML photo report rule (when user asks "html")

When the user asks for news "in html" / "as html" / "with photos":

1. NEVER use loose relative boxes (e.g. full-width 0.05,0.18,0.60,0.38) —
   they include blank body-copy white space and "suck". ALWAYS auto-detect
   TIGHT photo-only boxes and Read them yourself before writing HTML.
2. Detector (numpy+PIL, no cv2 needed): downscale to ~900px wide, coarse
   grid (~110 rows), mark cell photo-like if mean < 228 AND (channel spread
   > 25 OR std > 35). 4-connectivity only (8-connect merges banners across
   white gaps). Drop full-width merges (w > 92% page), tiny chips
   (w < 6% or h < 2%), and huge merges (area > 25% page). Padding 0.4% only.
   Save each box resized to 900px wide in `html/img/tight/pgNN_MM.jpg`.
   Reference implementation: the 13 Oct 2026 VSC run (98 tights, 14/page).
3. NO ADS by default: exclude classifieds, GVMC/municipal infographic ads,
   subscription strips, Change-of-Name, admissions, real-estate/job/phone
   blocks. News photos only (officials, construction, events, sports,
   festival idols, civic works, schools). If the user explicitly wants ads,
   put them in a separate clearly-labelled section.
4. Read EVERY tight crop you embed with `Read` yourself (at least the ones
   shown above the fold). Caption each photo with a little MORE info, not
   just a label: who/what is visible (clothes, actions, counts), setting
   (indoor/outdoor, backdrop, signage), why it matters (e.g. plantation
   drive, road trench, festival day), plus any English text verbatim
   (contacts, notice wording). Never invent Telugu body copy — if the
   headline text is blank in `_hr.jpg`, say the photo subject only.
5. Layout: `html/index.html` (or v2/v3), sections per page/theme, 2-col grid
   (1-col mobile), figure+figcaption per crop, full pages inside
   `<details>` only. English only, no Telugu script in your prose (source
   images unavoidably contain Telugu glyphs — that is source, not output).
6. Verify: open via `chrome-devtools new_page file:///.../index.html` +
   `take_screenshot`, Read the screenshot, fix white/merged crops before
   delivering. (`browser.preview` needs a connected desktop app — fall back
   to file path + screenshot proof.)

## Notes

- Edition pid changes per issue; eid is stable per district.
- Sakshi sister flow (verified 30 Sep 2026): open `https://epaper.sakshi.com/`,
  click `a.dropdown-item` for district (Visakhapatnam District:
  `seno 24`, `edid 104`, code `vzgVC`) → lands on
  `https://epaper.sakshi.com/Visakhapatnam_Dst?eid=104&edate=DD/MM/YYYY&pgid=<PGID>&device=desktop&view=3`.
  Page list via POST `/Home/GetAllpagespost`
  `{"editionid":106,"editiondate":"DD/MM/YYYY","email":"75513bcb7f"}`
  (106 = combined Vizag main; returns 21 pages with `XHighResolution`
  `..._hr.jpg` on `sakfs.sitcdn.com`). Download `XHighResolution`,
  Read all + PIL-crop all, English-only output. Same blank-body
  limitation as Eenadu applies.
