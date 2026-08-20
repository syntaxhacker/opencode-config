---
name: fish-audio-transcript
description: Convert any speech transcript into the exact JSON file the Fish Audio TTS Batch Chrome extension accepts for batch narration generation. Reads transcript.json / .srt / .vtt / plain text, optionally adds emotion tags, checks the 500-char-per-segment limit, and writes an upload-ready segments file. Use when preparing narration for fish.audio free-tier TTS, converting a video transcript to TTS segments, or wiring a transcript into the Fish TTS Batch extension popup.
---

# Fish Audio Transcript → Upload-Ready JSON

Turns a speech transcript into the JSON file the **Fish TTS Batch** extension
expects, so you can generate narration on fish.audio's free tier.

## The target format

The extension popup accepts EITHER of these and normalizes to `[{scene, text}]`:

```json
[ { "scene": "cover", "text": "So you want better answers from AI?" } ]
```

```json
{ "segments": [ { "scene": "cover", "text": "…" } ] }
```

Rules the file must satisfy:

- Each segment is `{ "scene": string, "text": string }`.
- `scene` is a short slug (no spaces — used for the output filename `nar-<scene>.mp3`).
- **`text` length ≤ 500 characters** (emotion tags count toward the limit on the app).
- Every segment fits the app's `500` per-generation cap; if a line is longer, split it
  into two scenes (`cover-1`, `cover-2`) — but keep scene slugs unique.

## Inputs accepted

| Input | How to detect / read |
| --- | --- |
| `transcript.json` | Segment array or `{segments:[...]}`; use `scene`/`id` + `text` |
| `.srt` / `.vtt` | Parse cue text; join per block; derive a scene slug from index or a map |
| Plain `.txt` | Split on blank lines (paragraph = one segment) or explicit `SCENE:` markers |
| Existing `nar-*.wav/mp3` names | Use as the scene slug map |

## Workflow

1. **Read the transcript.** Locate `transcript.json`, subtitle file, or script `.txt`.
   For a HyperFrames project the file is usually `transcript.json` with `segments[]`.

2. **Build segments** — one `{scene, text}` per spoken block.
   - If the input has `scene` keys already, keep them.
   - If it has `id` only, derive the slug from the id.
   - For subtitles/plain text, make slugs `scene-1`, `scene-2`, … or map by content.

3. **Apply emotion tags (optional but recommended).** Add ONE tag per line at the
   emotional beat — see `fish_audio_ref.md` for the tag set. Place rules:
   - Only tag emotionally-loaded lines; leave neutral teaching lines untagged.
   - Put the tag at the **start of the emotional sentence**, not mid-sentence:
     `[excited] Four ingredients. Role. Context. Task. Format.`
   - One primary emotion per sentence; don't stack; don't overuse in short text.
   - Tags count toward the 500-char limit — keep them short.

4. **Check the 500-char cap.** If any `text` exceeds 500 (with tags), split it and
   suffix the scene (`cover-1`, `cover-2`).

5. **Write the upload file** at `extension/transcript.json` (or the project's
   extension dir) as an **array** `[{scene, text}]` — the popup's "Load transcript"
   button takes `.json` files and the array form is the least ambiguous.

6. **Verify** with a quick script: scene slugs unique, no spaces in slugs, all
   `text` ≤ 500 chars, non-empty.

## Reference implementation

A runnable helper lives in this skill: `fish-transcript.py`. It reads
`transcript.json` / `.srt` / `.vtt` / `.txt` and writes the upload-ready array,
auto-splitting any line over the 500-char cap and slugifying scene names:

```bash
python3 ~/.config/opencode/skills/fish-audio-transcript/fish-transcript.py \
  path/to/transcript.json --out extension/segments.json
```

Equivalent logic for reference:

```python
import json, re

def slugify(s):
    s = re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')
    return s or 'scene'

def to_fish_transcript(data, max_chars=500):
    raw = data if isinstance(data, list) else data.get('segments', [])
    out = []
    for i, seg in enumerate(raw):
        text = str(seg.get('text', '')).strip()
        if not text:
            continue
        scene = slugify(seg.get('scene') or seg.get('id') or f'scene-{i+1}')
        # split long lines, suffixing the scene slug
        if len(text) <= max_chars:
            out.append({'scene': scene, 'text': text})
        else:
            parts, j = [], 1
            while len(text) > max_chars:
                cut = text.rfind(' ', 0, max_chars)
                if cut == -1: cut = max_chars
                parts.append(text[:cut]); text = text[cut:].strip()
            if text: parts.append(text)
            for p in parts:
                out.append({'scene': f'{scene}-{j}' if j > 1 else scene, 'text': p})
                j += 1
    return out
```

## Gotchas

- The extension downloads as `nar-<scene>.mp3` — scene slugs with `/`, spaces, or
  special chars break the filename. Slug everything.
- The popup persists state in `chrome.storage.local`; re-uploading a new file
  resets progress (Start clears progress too).
- Fish Audio generates **two samples** per trigger; the extension dedupes by task
  result and downloads one. That's expected — don't worry about duplicate files.
- If narration length matters for video timing, keep each segment's text close to
  the original scene's duration (roughly 3 chars per second of speech).
