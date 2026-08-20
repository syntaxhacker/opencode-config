---
name: kokoro-tts
description: Integrate Kokoro neural TTS into a Python project. Use when adding text-to-speech, wiring a TTS engine, generating narration/WAV segments locally, or extending a pluggable engine registry. Documents the exact pattern used in the PocketFlow Tutorial Video Generator (TTSBase + register_engine + get_tts_engine) with the Kokoro KPipeline adapter as the reference implementation.
---

# Kokoro TTS Integration

Local, on-device neural text-to-speech. Language-aware `KPipeline` (G2P +
voice synthesis) from the `kokoro` package. No API key, free, runs on
CPU/CUDA, voices lazily downloaded from HuggingFace.

## When to use

- Adding local TTS/narration to a Python app without an API key.
- Wiring Kokoro into a **pluggable engine registry** (the exact pattern
  this repo uses).
- Fetching per-segment WAV for slides/scripts and getting `duration_seconds`
  for ⌛ sync/timing.

## The registry pattern (reference architecture)

The repo integrates TTS so engines are swappable via one env var. Three files:

### 1. The engine contract — `utils/tts/base.py`

```python
class TTSBase:
    def generate(self, text: str, output_path: str,
                 voice: str = None, speed: float = 1.0) -> dict:
        raise NotImplementedError

    @property
    def name(self) -> str:
        return self.__class__.__name__.replace('Engine', '').lower()
```

The contract returns `{'audio_path': ..., 'duration_seconds': ...}` **always**
(a key part of the pattern — callers don't handle exceptions, they check the
path/`duration`).

### 2. The registry — `utils/tts/__init__.py`

```python
import os
from utils.tts.base import TTSBase

_ENGINES = {}

def register_engine(name: str, engine_cls):
    _ENGINES[name] = engine_cls

def get_tts_engine(name: str = None) -> TTSBase:
    name = name or os.environ.get('TTS_ENGINE', 'kokoro')   # default engine
    if name not in _ENGINES:
        raise ValueError(f"Unknown TTS engine '{name}'. Available: {list(_ENGINES.keys())}")
    return _ENGINES[name]()

from utils.tts.engines.kokoro_engine import KokoroEngine
register_engine('kokoro', KokoroEngine)
```

Engines select at call time: `get_tts_engine()` → reads `TTS_ENGINE` env var
(defaults to `kokoro`), returns an instance from the registry.

### 3. The Kokoro adapter — `utils/tts/engines/kokoro_engine.py`

This is the reference implementation. Full file:

```python
import locale, soundfile as sf, numpy as np
from kokoro import KPipeline
from utils.tts.base import TTSBase

# Kokoro's G2P depends on an English locale — set it at import time.
try:
    locale.setlocale(locale.LC_ALL, 'en_US.UTF-8')
except:
    try: locale.setlocale(locale.LC_ALL, 'C')
    except: pass

# Lazy singleton: model is ~82M weights + G2P. Build once, reuse forever.
# This makes the first generate() slow (model load) then fast.
_pipeline = None
def _get_pipeline(lang='a'):
    global _pipeline
    if _pipeline is None:
        _pipeline = KPipeline(lang_code=lang)  # lang 'a' = American English
    return _pipeline

DEFAULT_VOICE = 'af_heart'

class KokoroEngine(TTSBase):
    def generate(self, text: str, output_path: str,
                 voice: str = None, speed: float = 1.0) -> dict:
        voice = voice or DEFAULT_VOICE
        try:
            pipeline = _get_pipeline()
            audio_data = []
            sr = 24000                                   # Kokoro always 24 kHz
            for result in pipeline(text, voice=voice, speed=speed):
                audio_data.append(result.audio)
            if audio_data:
                full_audio = np.concatenate(audio_data)
                sf.write(output_path, full_audio, sr)
                dur = len(full_audio) / sr
                return {'audio_path': output_path, 'duration_seconds': dur}
        except Exception as e:
            print(f"Kokoro TTS error: {e}")              # swallow → empty result
        return {'audio_path': None, 'duration_seconds': 0}
```

## Consumer pattern — parallel per-segment generation

`generate_audio_for_content()` extracts speech blocks from a slide script, then
runs the engine in a thread pool (2 workers kept low — the model is not
re-entrant-per-voice safe and shares device):

```python
from utils.tts import get_tts_engine

engine = get_tts_engine()               # reads TTS_ENGINE env var
log(f"Generating {len(states)} TTS segments using {engine.name}...")

with ThreadPoolExecutor(max_workers=2) as executor:
    futures = []
    for state in states:                # each: {'speech_text', 'voice', 'content_index', ...}
        out_path = os.path.join(audio_dir, f'slide_audio_{i:03d}_segment.wav')
        futures.append(executor.submit(engine.generate, text, out_path,
                                       state.get('voice'), 1.0))
    for i, future in enumerate(futures):
        result = future.result()        # {'audio_path', 'duration_seconds'}
        # → build audio_map {idx: {path, duration, start_time, end_time, ...}}
```

Use the returned `duration_seconds` to drive slide/fragment timing.

## Kokoro API essentials

```python
from kokoro import KPipeline

pipeline = KPipeline(lang_code='a')          # 'a' US-English; 'b' British; 'j' ja; 'z' zh
for result in pipeline(text, voice='af_heart', speed=1.0):
    # result.audio  -> torch.FloatTensor, SAMPLE RATE = 24000
    # result.graphemes / result.phonemes     -> text & phoneme breakdown
    # result.output.pred_dur                 -> phoneme duration timestamps
```

- **Signature & returns** — `pipeline.__call__(text, voice, speed=1.0,
  split_pattern=r'\n+', model=None)`. Yields `KPipeline.Result` per chunk. Long
  text is chunked (English chunks at ~510 phonemes; non-English ~400 chars).
- **Voice model** — `af_*` = American female, `am_*` = American male, `bf_*` =
  British female, etc. `load_voice` lazily downloads `<repo>/voices/<voice>.pt`
  from HuggingFace on first use. Default voice in this repo: `af_heart`.
- **Model download** — defaults to repo `hexgrad/Kokoro-82M` at init. Pass
  `repo_id=...` to suppress the warning.
- **Device** — auto-selects CUDA if available else CPU. Pass `device='cpu'` to
  force CPU (Kokoro-82M runs fine on CPU, just slower).
- **Sample rate** — **always 24 kHz**. Keep `sr = 24000`. Don't reference a
  config-driven rate here (the openrouter/elevenlabs engines transcode to
  24 kHz to keep all engines consistent).

## Gotchas

- **Locale** — G2P may fail with a non-English locale. The adapter forces
  `en_US.UTF-8` (falls back to `C`) at import time. Keep this.
- **Model warm-up** — first `generate()` loads ~82M weights + G2P (a few
  seconds). The lazy singleton (`_pipeline`) ensures it's loaded once. Build it
  early or warm up at startup to avoid a stall on the first segment.
- **Error swallowing** — the adapter returns `{'audio_path': None,
  'duration_seconds': 0}` on failure and prints to stdout. Callers check the
  path/duration rather than raising. Match this so a single bad segment doesn't
  kill a batch.
- **Concatenate audio** — a single `pipeline(...)` call may yield multiple
  `Result`s (text gets chunked). Always collect `result.audio` into a list and
  `np.concatenate` before `sf.write`, or you'll only keep the last chunk.
- **Threading** — the singleton pipeline isn't safely shared across threads for
  concurrent generation per different voices. Keep workers low (2) or serialize.
- **Install** — `pip install kokoro>=0.9.2` (verified 0.9.4). Requires PyTorch.
- **Voice must match pipeline language** — an `af_*` (US) voice into a
  British (`b`) pipeline logs a language-mismatch warning; use voices matching
  `lang_code` for best quality.

## Environment

- `TTS_ENGINE` — selects the engine; default `kokoro` (set in `config.py`).
- No key required for Kokoro (unlike `elevenlabs`/`openrouter` engines which
  need `ELEVENLABS_API_KEY` / `OPENROUTER_API_KEY`).
- `HF_TOKEN` — optional; suppresses HuggingFace download warnings.