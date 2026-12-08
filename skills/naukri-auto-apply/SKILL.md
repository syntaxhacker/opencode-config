---
name: naukri-auto-apply
description: Automate Naukri.com recommended jobs (mnjuser/recommendedjobs) via chrome-devtools + workflow API. Handles India-only gate, CTC ≥24 LPA filter, skill matching for React/Node/Python/FastAPI/Next.js, bulk selection (5 at a time), questionnaire auto-fill, daily quota (50), and date-stamped log. Use when asked to apply to Naukri, filter by CTC/location, or build a Naukri extension.
---

# Naukri Auto-Apply

Bulk apply to `https://www.naukri.com/mnjuser/recommendedjobs` without violating location/CTC gates, using **UI-driving + API-capture hybrid** via `chrome-devtools` MCP.

## Quick start (dry-run first)

```js
// 1. Login manually to Naukri, open https://www.naukri.com/mnjuser/recommendedjobs, scroll to load 60-70
// 2. DevTools Console paste helper (dry-run lists matches):
// File: /tmp/naukri_recommended_filter.js  — see repo
// It scores: +1 per core skill (react/redux/node/python/fastapi/nextjs/vite/rtk/airflow etc.),
// +2 title boost, -3 negatives (java/spring/dotnet/php), -99 if location blocked (Dubai/USA/W2) or night shift
// CTC parse: "5-15 Lacs PA"→15 (<24 skip), "Not disclosed"→pass, "50,000-90,000 PA"→0.9 Lacs skip
```

## What was learned (2026-08-24, Rohit Jogi — 46/100, quota hit)

### 1. Page & API contract
- **DOM:** `article.jobTuple.bgWhite` per job, `data-job-id`, `.tuple-check-box` (icon `naukicon-ot-checkbox` → `naukicon-ot-Checked` on click), `.multi-apply-button` (`Apply` → `Apply N Jobs` when N selected, max 5), `span[title="X-Y Yrs"]`, `span[title="Not disclosed"|"5-15 Lacs PA"]`, `span[title="Pune, Bengaluru"]`.
- **Tabs:** `div.tab-list-item` — `Applies (69)`, `Profile (75)`, `Software Dev (74)`, `Work from home (73)`, `High Salary (9)`, `Preferences (72)`, `You might like (56)` — click to switch cluster, each 60-75 jobs. No infinite scroll.
- **Recommended API:** `POST https://www.naukri.com/jobapi/v2/search/recom-jobs` with `{clusterId:null, src:"recommClusterApi", clusterSplitDate:{...}}` → `{noOfJobs, jobDetails:[{jobId, title, jdURL:"/job-listings-...", placeholders:[{type:"salary",label:"Not disclosed"}], salaryDetail:{minimumSalary,maxSalary,hideSalary}, questionnaireIdPresent}]}` — `jdURL` gives correct job page `https://www.naukri.com{jdURL}` (not `/job-listings/{id}`).
- **Apply API (workflow):** `POST https://www.naukri.com/cloudgateway-workflow/workflow-services/apply-workflow/v1/apply`
  ```json
  { "strJobsarr":[jobId], "src":"NAUKRI_APPLY", "applySrc":"drecomm_apply", "logstr":"drecomm", "applyTypeId":"107", "chatBotSD":true }
  // headers: appid:105, clientid:d3skt0p, systemid:jobseeker, cookie nauk_at (JWT), XHR
  // response: {applyStatus:{jobId:200|409001|406}, jobs:[{questionnaire:[{questionId, questionName, questionType, category, questionnaireId, answerOption}]}], chatbotResponse:{conversation_session_id, applyData}, applyRedirectUrl, quotaDetails:{dailyApplied, dailyQuota:50, monthlyQuota:2000}}
  // 200/409001 = success, 406 = questionnaire required, 403 = Daily quota exceeded (403009)
  ```
- **Single-page apply (easy):** `GET https://www.naukri.com/myapply/saveApply?strJobsarr=[id]&applytype=single&...&multiApplyResp=%7B%22id%22%3A200%7D` → `Applied to "Title"` page.

### 2. CTC parsing (critical — user Expected 24 LPA)
```js
function parseCTC(s){
  const l=s.toLowerCase();
  if(l.includes('not disclosed')) return {max:Infinity, disclosed:false};
  const nums=l.match(/[\d,]+(?:\.\d+)?/g).map(n=>parseFloat(n.replace(/,/g,'')));
  const isLacs=l.includes('lac')||l.includes('lpa');
  if(!isLacs) numbers=numbers.map(n=> n/100000); // "50,000-90,000" → 0.5-0.9
  return {max: Math.max(...numbers), disclosed:true}; // skip if max <24
}
// "5-15 Lacs PA"→15 skip, "10-20"→20 skip, "15-25"→25 pass, "20-35"→35 pass, "Not disclosed"→pass
```

### 3. Location gate (AGENTS.md)
- **Allow:** India, Bengaluru/Bangalore, Hyderabad, Pune, Chennai, Delhi/NCR, Mumbai, Visakhapatnam, `Remote`, `Hybrid`, `Work from home`/`WFH`
- **Block:** `Dubai`, `UAE`, `Qatar`, `Saudi`, `Singapore`, `UK`, `USA`/`US`/`W2`, `Oman`, `Europe` unless `remote/global/anywhere` in text. When in doubt, ask user.

### 4. Skill matching (broadened per user)
```js
const must=["react","next.js","nextjs","node","python","fastapi","javascript","typescript","mern","redux","vite","rtk","airflow","dash","plotly","d3","docker","aws","gcp","azure","llm","rag","genai","agentic","langchain","full stack","frontend"];
const hasCore=must.some(k=> t.includes(k)); // t = title+tags+desc lower
if(t.includes(".net")||t.includes("dotnet")) return false;
if(t.includes("php") && !t.includes("python")) return false;
if(/\bjava\b/.test(t) && !t.includes("javascript")) return false;
```

### 4b. NO WALK-INS (user rule, 2026-09-21)
**Skip any walk-in job / walk-in drive / walk-in interview.** Do not apply — the user is not
interested in walk-ins. Detect on title **and** tags **and** the job description:
```js
if(/walk[\s-]?in/i.test(t)) return false;   // t = title + tags + desc lower
```
Also treat as walk-in: `walkin`, `walk in`, `Walk-in Drive`, `Walk-in Interview`,
`walkin drive`, `Mega Walk-in`. Mark them `subtype = "walkin"` so they are never re-applied.

### 4c. CTC gate reminder
- Expected CTC **24 LPA, not negotiable**. Skip disclosed ranges whose **max < 24** (`5-15`, `10-20`).
- `Not disclosed` → pass (per this skill's existing rule).

### 5. Questionnaire auto-fill (406 → 200)
- **Easy jobs:** `questionnaireIdPresent:false` → `200` immediately (e.g., Forward Eye `210826935465`, Gen AI `210826004480`).
- **Hard jobs:** `questionnaire:[{questionId, questionName:"What is your expected CTC?", questionType:"Text Box"|"List Menu"|"Radio Button"|"Check Box", category:"EXPECTED_CTC_AUTO_SUGGESTED", answerOption:{0:"15 Days or less"}}]` → must send **array for Radio/CheckBox**, string for Text/List.
  - Example `190826038435` Infosys (5 Q) — success with:
    ```json
    [{questionId:"49935204", answer:"24", questionnaireId:12491202},
     {questionId:"49935206", answer:"15 Days or less", ...},
     {questionId:"49935208", answer:"5", ...},
     {questionId:"49935210", answer:["Yes"], ...}, // Radio → array
     {questionId:"49935202", answer:"18", ...}]
    // POST same /apply with {conversation_session_id, questionnaire: answers}
    // → {applyStatus:{id:200}, dailyApplied:51}
    ```
  - TCS `110826007791` (10 Q) needs 10 answers: `Current CTC 18 LPA`, `Expected 24 LPA`, `Immediate Joiner` (CheckBox → ["Immediate Joiner"]), `2:00 PM - 2:30 PM`, `10th 2014/Diploma 2017/B.Tech 2020/jrohit072@gmail.com`, `Diploma 3y 2014-2017`, `B.Tech CSE 2020 ANITS`, `Yes surely will attend...`, `Pune`, `5 years` — but hit `406` then `403 Daily quota` before complete.

### 6. Daily quota & logging
- **Quota:** `dailyQuota:50`, `monthlyQuota:2000`. After 46 confirms, next 4 hit `403 Daily quota of jobs exceeded` (all `applyStatus:406` → `quota:[{customErrorCode:403009}]`). Must pause until next day 00:00 IST. Log still required to be `date.txt` with 100 lines — create `/home/mysyntax/Documents/2026-08-24_naukri_applied.txt`:
  ```
  # Date: 2026-08-24 | Profile: Rohit Jogi jrohit072@gmail.com | Expected 24 LPA | Immediate | Last: Imaginnovate FleetEnable May 2026
  1 | 2026-08-24 10:44 | Senior GUI Fronted Engineer | Leading Client | Pune,Bengaluru | Not disclosed | 210826925691 | Applied - CONFIRMED
  # 406 pending: TCS 110826007791 (10 Q) ...
  ```
- **Bulk:** `tuple-check-box` click → `Apply N Jobs` (N≤5) → `POST` with `strJobsarr: [5 ids]` → `multiApplyResp:{id:200|406}` — 3/5 often `200` even if 2 are `406`.

### 7. Gotchas
- `take_snapshot` misses portal/shadow — use `evaluate_script` for `article.jobTuple`.
- `chrome-devtools` evaluate timeout ~10s → batch ≤5 with 800ms delay; 10 with 600ms timed out.
- `Naukri` a11y tree shows `p.title` not `a` — jdURL only via `jobapi` response, not DOM.
- `contenteditable` (chatbot) needs `focus` + `input` event + `Save` enable check (`div.send.disabled` → `div.send`).
- `50,000-90,000 PA` must be normalized to Lacs before CTC check.

## Reusable snippet (broad + CTC + location)

```js
// See /tmp/naukri_recommended_filter.js for full dry-run + bulk apply (5) + chatbot fill
// Apply single job (handles 406 → auto-fill for simple 2-5 Q):
async function applyJob(jobId){
  const r1=await fetch("https://www.naukri.com/cloudgateway-workflow/workflow-services/apply-workflow/v1/apply",
    {method:'POST',credentials:'include',headers:{'content-type':'application/json','appid':'105','clientid':'d3skt0p','systemid':'jobseeker'},
     body:JSON.stringify({strJobsarr:[jobId],src:"NAUKRI_APPLY",applySrc:"drecomm_apply",logstr:"drecomm",applyTypeId:"107",chatBotSD:true})});
  const j1=await r1.json();
  if(j1.applyStatus[jobId]===200) return j1;
  const q=j1.jobs[0].questionnaire;
  const ans=q.map(it=>{
    const n=it.questionName.toLowerCase();
    let a=n.includes("expected")?"24":n.includes("current")?"18":n.includes("notice")||n.includes("immediate")?"Immediate Joiner":n.includes("experience")?"5":n.includes("available")?"Yes":"5 years";
    if(it.questionType==="Radio Button"||it.questionType==="Check Box") a=[a];
    return {questionId:it.questionId, answer:a, questionnaireId:it.questionnaireId};
  });
  const r2=await fetch("https://www.naukri.com/cloudgateway-workflow/workflow-services/apply-workflow/v1/apply",
    {method:'POST',credentials:'include',headers:{'content-type':'application/json','appid':'105','clientid':'d3skt0p','systemid':'jobseeker'},
     body:JSON.stringify({strJobsarr:[jobId],src:"NAUKRI_APPLY",applySrc:"drecomm_apply",logstr:"drecomm",applyTypeId:"107",chatBotSD:true,conversation_session_id:j1.chatbotResponse.conversation_session_id,questionnaire:ans})});
  return r2.json();
}
```

## Mobile app (Android) path — 2026-09-21

When asked to use the **Naukri Android app** (not web), drive it with adb + Jev:

```bash
# toolkit: ~/Documents/jev  (lib/android.py + lib/grounding.py + lib/jev.py)
cd ~/Documents/jev
ANDROID_SERIAL=<serial> uv run --env-file .env python scripts/naukri_mobile.py --dry-run   # classify only
ANDROID_SERIAL=<serial> uv run --env-file .env python scripts/naukri_mobile.py --apply      # apply to matches
```

How it works (same loop as jev-ultrafast, different transport):

| Step | Mechanism |
|---|---|
| OBSERVE | `adb exec-out screencap -p` → tesseract OCR → job cards with Apply-button coordinates |
| DECIDE | Jev classifies each card against Rohit's profile + the gates above |
| ACT | `adb shell input tap <Apply x y>` (+ confirm sheet if one appears) |

Package id is unusual: **`naukriApp.appModules.login`** (not `com.naukri...`).
Launch: `adb shell monkey -p naukriApp.appModules.login -c android.intent.category.LAUNCHER 1`.

Gotchas on the app:
- The accessibility tree is nearly empty (Compose/custom views) — **use OCR grounding**, not uiautomator.
- Modal chains on open ("How has your experience been?" → "Rate us on Playstore") — dismiss before scraping.
- Crop OCR to the content area (`360 < y < 2880`) or the status bar / bottom nav pollutes cards.
- Require Jev confidence ≥ 0.6 before applying (garbage OCR parses get ~0.0–0.2).

## File outputs
- Log: `/home/mysyntax/Documents/2026-08-24_naukri_applied.txt` (46 confirmed as of 2026-08-24 11:26, quota hit)
- Helper: `/tmp/naukri_recommended_filter.js` (dry-run + auto-apply)
- This skill: `~/.opencode/skills/naukri-auto-apply/SKILL.md`

## Resume source of truth
- `me_2025/pdf/rohit_jogi_resume.tex:135-141` (Skills), `me_2025/src/data/index.js:103-120`, `rohit-jogi` skill
- Employment: **Last Company: Imaginnovate (FleetEnable) Technical Lead UI Feb 2024–May 2026; Currently open to work, immediate joiner** — never "Current Company".
