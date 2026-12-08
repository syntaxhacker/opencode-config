#!/usr/bin/env python3
"""
check_free_models_tps.py
------------------------

Measure tokens-per-second (TPS) for every *free* model configured in OpenCode.

How it works
------------
1. Lists all models via `opencode models`.
2. Treats a model as "free" when its id ends with `:free` (OpenRouter) or
   `-free` (opencode / opencode-go) — the suffix OpenCode attaches to free
   model ids.
3. For each free model, sends a streaming chat completion to the model's
   provider API and measures output_tokens / elapsed_seconds.
4. Prints a table sorted by TPS (highest first) and writes machine-readable
   JSON results to a file.

Provider base URLs / API keys are read from OpenCode's auth store
(~/.local/share/opencode/auth.json) with environment-variable overrides:

  openrouter -> https://openrouter.ai/api/v1         (OPENROUTER_API_KEY)
  nvidia     -> https://integrate.api.nvidia.com/v1   (NVIDIA_API_KEY)
  deepseek   -> https://api.deepseek.com/v1           (DEEPSEEK_API_KEY)
  xai        -> https://api.x.ai/v1                   (XAI_API_KEY)

opencode-go / opencode are OpenCode's own hosted services; their public
chat-completions endpoint is not documented, so they are listed but skipped
(use `opencode run --model <model> --format json "<prompt>"` to test them
manually).

Requirements: python3 (stdlib + aiohttp).

Usage:
    python3 check_free_models_tps.py [--limit N] [--concurrency N]
                                     [--provider NAME] [--output FILE]
                                     [--list]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from typing import Any

import aiohttp

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

OPENCODE_BIN = os.path.expanduser("~/.opencode/bin/opencode")
AUTH_STORE = os.path.expanduser("~/.local/share/opencode/auth.json")

# prompt used for every model — long enough to get a stable TPS reading,
# short enough to finish quickly.
PROMPT = "Count from 1 to 150, one number per line, with no other text."
MAX_TOKENS = 400
REQUEST_TIMEOUT = 120  # seconds

# provider -> base URL for the OpenAI-compatible chat completions API
PROVIDER_BASE_URL: dict[str, str] = {
    "openrouter": "https://openrouter.ai/api/v1",
    "nvidia": "https://integrate.api.nvidia.com/v1",
    "deepseek": "https://api.deepseek.com/v1",
    "xai": "https://api.x.ai/v1",
}

# providers whose chat API we can reach directly with a stored key
DIRECT_PROVIDERS = {"openrouter", "nvidia", "deepseek", "xai"}

# env-var name per provider (fallback when the auth store lacks a key)
ENV_KEY: dict[str, str] = {
    "openrouter": "OPENROUTER_API_KEY",
    "nvidia": "NVIDIA_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
    "xai": "XAI_API_KEY",
    "opencode-go": "OPENCODE_GO_API_KEY",
    "opencode": "OPENCODE_API_KEY",
}


@dataclass
class ModelResult:
    model: str
    provider: str
    status: str  # ok | skipped | error
    tps: float | None = None
    tokens: int | None = None
    seconds: float | None = None
    tokens_source: str | None = None  # "usage" | "estimate"
    error: str | None = None
    first_token_ms: float | None = None

    def to_row(self) -> list[str]:
        tps = f"{self.tps:6.1f}" if self.tps is not None else "   n/a"
        tokens = str(self.tokens) if self.tokens is not None else "n/a"
        secs = f"{self.seconds:.2f}s" if self.seconds is not None else "n/a"
        return [self.model, self.provider, self.status.upper(), tps, tokens, secs,
                self.error or ""]


# ---------------------------------------------------------------------------
# Discovery
# ---------------------------------------------------------------------------

def list_models(opencode_bin: str = OPENCODE_BIN) -> list[str]:
    """Return every model id advertised by `opencode models`."""
    try:
        out = subprocess.check_output(
            [opencode_bin, "models"], text=True, stderr=subprocess.DEVNULL
        )
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        raise SystemExit(f"failed to run `opencode models`: {exc}") from exc
    return [line.strip() for line in out.splitlines() if line.strip()]


def free_models(models: list[str]) -> list[tuple[str, str]]:
    """Filter free models, returning (model_id, provider) pairs.

    OpenCode marks free models with a `:free` (OpenRouter) or `-free`
    (opencode / opencode-go) suffix.
    """
    result: list[tuple[str, str]] = []
    for model_id in models:
        provider = model_id.split("/", 1)[0]
        if model_id.endswith(":free") or model_id.endswith("-free"):
            result.append((model_id, provider))
    return result


def load_auth_keys(auth_store: str = AUTH_STORE) -> dict[str, str]:
    """Read API keys from OpenCode's auth store, fall back to env vars."""
    keys: dict[str, str] = {}
    try:
        with open(auth_store, "r", encoding="utf-8") as fh:
            store = json.load(fh)
        for provider, creds in store.items():
            if isinstance(creds, dict) and creds.get("type") == "api" and creds.get("key"):
                keys[provider] = creds["key"]
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    # env vars override / fill gaps
    for provider, env in ENV_KEY.items():
        val = os.environ.get(env)
        if val:
            keys[provider] = val
    return keys


# ---------------------------------------------------------------------------
# TPS measurement
# ---------------------------------------------------------------------------

async def measure_tps(
    model_id: str,
    provider: str,
    api_key: str | None,
    base_url: str,
    sem: asyncio.Semaphore,
) -> ModelResult:
    """Stream a chat completion and measure output TPS for one model."""
    # model param sent to the API: strip the provider prefix, keep :free/-free
    model_param = model_id.split("/", 1)[1] if "/" in model_id else model_id

    async with sem:
        if api_key is None:
            return ModelResult(
                model=model_id,
                provider=provider,
                status="skipped",
                error="no API key available for provider",
            )

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        body: dict[str, Any] = {
            "model": model_param,
            "messages": [{"role": "user", "content": PROMPT}],
            "stream": True,
            "stream_options": {"include_usage": True},
            "max_tokens": MAX_TOKENS,
        }

        start = time.monotonic()
        first_token_time: float | None = None
        content_chars = 0
        completion_tokens: int | None = None
        tokens_source = "estimate"

        try:
            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
            ) as session:
                async with session.post(
                    f"{base_url}/chat/completions",
                    headers=headers,
                    json=body,
                ) as resp:
                    if resp.status >= 400:
                        body_text = await resp.text()
                        return ModelResult(
                            model=model_id,
                            provider=provider,
                            status="error",
                            error=f"HTTP {resp.status}: {body_text[:200]}",
                        )
                    async for raw_line in resp.content:
                        line = raw_line.decode("utf-8", errors="replace").strip()
                        if not line or not line.startswith("data: "):
                            continue
                        data = line[len("data: "):]
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                        except json.JSONDecodeError:
                            continue
                        # accumulate textual content
                        choices = chunk.get("choices") or []
                        if choices:
                            delta = choices[0].get("delta") or {}
                            content = delta.get("content") or ""
                            if content:
                                if first_token_time is None:
                                    first_token_time = time.monotonic()
                                content_chars += len(content)
                        # capture usage when the provider streams it
                        usage = chunk.get("usage")
                        if usage and usage.get("completion_tokens") is not None:
                            completion_tokens = int(usage["completion_tokens"])
                            tokens_source = "usage"

        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 — report per-model, keep going
            return ModelResult(
                model=model_id,
                provider=provider,
                status="error",
                error=f"{type(exc).__name__}: {exc}",
            )

        elapsed = time.monotonic() - start
        if elapsed <= 0:
            elapsed = 1e-6

        tokens = completion_tokens if completion_tokens is not None else max(1, round(content_chars / 4))
        if completion_tokens is None:
            tokens_source = "estimate"
        tps = tokens / elapsed

        return ModelResult(
            model=model_id,
            provider=provider,
            status="ok",
            tps=round(tps, 2),
            tokens=tokens,
            seconds=round(elapsed, 3),
            tokens_source=tokens_source,
            first_token_ms=round((first_token_time - start) * 1000, 1)
            if first_token_time is not None
            else None,
        )


async def measure_tps_via_opencode_run(
    model_id: str, provider: str, sem: asyncio.Semaphore
) -> ModelResult:
    """Measure throughput for opencode-hosted models via `opencode run`.

    This is slower than a direct API call and includes OpenCode overhead
    (session setup, tool handling, etc.), so treat the number as an
    approximation rather than a pure model TPS.
    """
    async with sem:
        cmd = [
            OPENCODE_BIN,
            "run",
            "--model",
            model_id,
            "--format",
            "json",
            PROMPT,
        ]
        start = time.monotonic()
        output_chars = 0
        first_text_start: float | None = None
        last_text_end: float | None = None

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout, _stderr = await asyncio.wait_for(
                    proc.communicate(), timeout=REQUEST_TIMEOUT
                )
            except asyncio.TimeoutError:
                proc.kill()
                return ModelResult(
                    model=model_id,
                    provider=provider,
                    status="error",
                    error="opencode run timed out",
                )
        except Exception as exc:  # noqa: BLE001
            return ModelResult(
                model=model_id,
                provider=provider,
                status="error",
                error=f"{type(exc).__name__}: {exc}",
            )

        for line in stdout.decode("utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("type") != "text":
                continue
            part = event.get("part") or {}
            text = part.get("text") or ""
            if text:
                output_chars += len(text)
            t = part.get("time") or {}
            if t.get("start") is not None:
                ms = t["start"]
                if first_text_start is None or ms < first_text_start:
                    first_text_start = ms
            if t.get("end") is not None:
                ms = t["end"]
                if last_text_end is None or ms > last_text_end:
                    last_text_end = ms

        elapsed = time.monotonic() - start
        if first_text_start is not None and last_text_end is not None:
            # use the model's own reported text span (excludes opencode overhead)
            elapsed = (last_text_end - first_text_start) / 1000.0
        if elapsed <= 0:
            elapsed = 1e-6

        tokens = max(1, round(output_chars / 4))
        return ModelResult(
            model=model_id,
            provider=provider,
            status="ok",
            tps=round(tokens / elapsed, 2),
            tokens=tokens,
            seconds=round(elapsed, 3),
            tokens_source="estimate",
            first_token_ms=None,
        )


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

async def run_all(
    targets: list[tuple[str, str]],
    keys: dict[str, str],
    concurrency: int,
    provider_filter: str | None,
    include_opencode_run: bool = False,
) -> list[ModelResult]:
    results: list[ModelResult] = []
    sem = asyncio.Semaphore(concurrency)
    queue: list[asyncio.Task] = []

    for model_id, provider in targets:
        if provider_filter and provider != provider_filter:
            continue
        if provider not in DIRECT_PROVIDERS:
            if include_opencode_run and provider in {"opencode-go", "opencode"}:
                queue.append(
                    asyncio.create_task(
                        measure_tps_via_opencode_run(model_id, provider, sem)
                    )
                )
            else:
                results.append(
                    ModelResult(
                        model=model_id,
                        provider=provider,
                        status="skipped",
                        error=(
                            f"no direct chat API endpoint for provider '{provider}'; "
                            "test with: opencode run --model "
                            f"{model_id} --format json \"{PROMPT}\""
                        ),
                    )
                )
            continue
        api_key = keys.get(provider)
        base_url = PROVIDER_BASE_URL[provider]
        queue.append(
            asyncio.create_task(measure_tps(model_id, provider, api_key, base_url, sem))
        )

    for coro in asyncio.as_completed(queue):
        results.append(await coro)
    return results


def print_table(results: list[ModelResult]) -> None:
    ok = [r for r in results if r.status == "ok"]
    ok.sort(key=lambda r: (r.tps or 0), reverse=True)

    headers = ["model", "provider", "status", "tps", "tokens", "time", "tokens_src", "error"]

    def trunc(s: str, n: int = 44) -> str:
        return s if len(s) <= n else s[: n - 1] + "…"

    rows = []
    for r in ok:
        rows.append(
            [
                trunc(r.model),
                trunc(r.provider),
                r.status.upper(),
                f"{r.tps:6.1f}" if r.tps is not None else "   n/a",
                str(r.tokens) if r.tokens is not None else "n/a",
                f"{r.seconds:.2f}s" if r.seconds is not None else "n/a",
                r.tokens_source or "-",
                "",
            ]
        )
    for r in results:
        if r.status != "ok":
            rows.append(
                [
                    trunc(r.model),
                    trunc(r.provider),
                    r.status.upper(),
                    "   n/a",
                    "n/a",
                    "n/a",
                    "-",
                    trunc(r.error or "", 60),
                ]
            )

    widths = [max(len(h), max((len(str(r[i])) for r in rows), default=0)) for i, h in enumerate(headers)]

    def fmt(row: list[str]) -> str:
        return "  ".join(str(c).ljust(w) for c, w in zip(row, widths))

    print(fmt(headers))
    print(fmt(["-" * len(h) for h in headers]))
    for row in rows:
        print(fmt(row))

    print()
    if ok:
        best = ok[0]
        print(f"fastest : {best.model} ({best.provider}) — {best.tps} tok/s")
        print(f"measured: {len(ok)} free model(s)")
    skipped = [r for r in results if r.status == "skipped"]
    errors = [r for r in results if r.status == "error"]
    if skipped:
        print(f"skipped : {len(skipped)} (no direct API endpoint; use --include-opencode-run)")
    if errors:
        print(f"errors  : {len(errors)}")


def save_json(results: list[ModelResult], path: str) -> None:
    payload = {
        "prompt": PROMPT,
        "max_tokens": MAX_TOKENS,
        "results": [asdict(r) for r in results],
    }
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    print(f"results written to {path}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    ap = argparse.ArgumentParser(
        description="Check tokens-per-second for all free models in OpenCode."
    )
    ap.add_argument("--limit", type=int, default=0, help="max models to test (0 = all)")
    ap.add_argument("--concurrency", type=int, default=5, help="parallel direct-API requests")
    ap.add_argument("--provider", help="only test this provider (e.g. openrouter)")
    ap.add_argument(
        "--include-opencode-run",
        action="store_true",
        help=(
            "also measure opencode-go / opencode models via `opencode run --format json` "
            "(slow, includes OpenCode overhead)"
        ),
    )
    ap.add_argument("--output", default="free_models_tps.json", help="JSON output path")
    ap.add_argument("--list", action="store_true", help="list free models and exit")
    args = ap.parse_args()

    models = list_models()
    frees = free_models(models)

    print(f"discovered {len(models)} models, {len(frees)} free")
    if args.list:
        for model_id, provider in frees:
            print(f"  {model_id}  [{provider}]")
        return

    # provider filter first, then limit (more intuitive ordering)
    if args.provider:
        frees = [f for f in frees if f[1] == args.provider]
    if args.limit:
        frees = frees[: args.limit]

    keys = load_auth_keys()
    results = asyncio.run(
        run_all(
            frees,
            keys,
            args.concurrency,
            args.provider,
            include_opencode_run=args.include_opencode_run,
        )
    )
    print_table(results)
    save_json(results, args.output)


if __name__ == "__main__":
    main()
