#!/usr/bin/env python3
"""Convert a speech transcript into the JSON file the Fish Audio TTS Batch
extension accepts for batch narration generation.

Usage:
    fish-transcript.py transcript.json [--out segments.json] [--max 500]
    fish-transcript.py script.txt [--out segments.json]
    fish-transcript.py subtitles.srt [--out segments.json]

Inputs:
  transcript.json  -> array or {"segments":[...]} with scene/id + text
  .txt             -> paragraphs split on blank lines; scene-1, scene-2, ...
  .srt / .vtt      -> subtitle cue text joined per block

Output: an array [{scene, text}] where every text <= max chars.
"""
import json, re, sys

MAX_CHARS = 500

def slugify(s):
    s = re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')
    return s or 'scene'

def split_long(scene, text, max_chars):
    out, j = [], 1
    while len(text) > max_chars:
        cut = text.rfind(' ', 0, max_chars)
        if cut == -1:
            cut = max_chars
        out.append(text[:cut].strip())
        text = text[cut:].strip()
    if text:
        out.append(text)
    if len(out) == 1:
        return [{'scene': scene, 'text': out[0]}]
    return [{'scene': f'{scene}-{i}' if i > 1 else scene, 'text': p}
            for i, p in enumerate(out, start=1)]

def parse_srt(path):
    text = open(path, encoding='utf-8').read()
    blocks = re.split(r'\n\s*\n', text)
    cues = []
    for b in blocks:
        lines = [l.strip() for l in b.splitlines() if l.strip()]
        # drop numeric index + timestamp line, keep the rest as cue text
        body = [l for l in lines if '-->' not in l and not re.fullmatch(r'\d+', l)]
        if body:
            cues.append(' '.join(body))
    return cues

def parse_txt(path):
    text = open(path, encoding='utf-8').read()
    return [p.strip() for p in re.split(r'\n\s*\n', text) if p.strip()]

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = None
    max_chars = MAX_CHARS
    for i, a in enumerate(sys.argv):
        if a == '--out' and i + 1 < len(sys.argv): out = sys.argv[i + 1]
        if a == '--max' and i + 1 < len(sys.argv): max_chars = int(sys.argv[i + 1])
    if not args:
        print(__doc__); sys.exit(1)
    path = args[0]
    ext = path.rsplit('.', 1)[-1].lower()

    if ext == 'json':
        data = json.load(open(path, encoding='utf-8'))
        raw = data if isinstance(data, list) else data.get('segments', [])
    elif ext in ('srt', 'vtt'):
        raw = [{'text': c} for c in parse_srt(path)]
    else:
        raw = [{'text': t} for t in parse_txt(path)]

    segments = []
    for i, seg in enumerate(raw):
        text = str(seg.get('text', '')).strip()
        if not text:
            continue
        scene = slugify(seg.get('scene') or seg.get('id') or f'scene-{i+1}')
        segments.extend(split_long(scene, text, max_chars))

    # verify
    slugs = [s['scene'] for s in segments]
    assert len(slugs) == len(set(slugs)), 'duplicate scene slugs after split'
    for s in segments:
        assert len(s['text']) <= max_chars, f"{s['scene']} too long: {len(s['text'])}"
        assert ' ' not in s['scene'], f"scene has space: {s['scene']}"

    out_path = out or 'fish-audio-segments.json'
    json.dump(segments, open(out_path, 'w'), indent=2, ensure_ascii=False)
    print(f"wrote {out_path}: {len(segments)} segments")
    for s in segments:
        print(f"  {s['scene']:16s} {len(s['text']):4d} | {s['text'][:50]}")

if __name__ == '__main__':
    main()
