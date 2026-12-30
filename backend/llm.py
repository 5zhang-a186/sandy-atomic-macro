"""OpenAI 兼容的流式规划模型调用，带首字硬超时。"""
from __future__ import annotations

import json
import queue
import threading
from urllib.request import Request, urlopen

from . import config

FIRST_TOKEN_TIMEOUT = 120
IDLE_TIMEOUT = 120


def _iter_sse(prompt, model, base_url, api_key, temperature, max_tokens):
    key = api_key or config.LLM_API_KEY
    if not key:
        raise RuntimeError("尚未配置规划模型 API Key")
    endpoint = (base_url or config.LLM_BASE_URL).rstrip("/") + "/chat/completions"
    payload = json.dumps({
        "model": model or config.LLM_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": max_tokens or config.LLM_MAX_TOKENS,
        "stream": True,
    }, ensure_ascii=False).encode("utf-8")
    request = Request(endpoint, data=payload, method="POST", headers={
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
    })
    with urlopen(request, timeout=IDLE_TIMEOUT) as response:
        for raw_line in response:
            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            if not data:
                continue
            event = json.loads(data)
            choices = event.get("choices") or []
            if not choices:
                continue
            content = (choices[0].get("delta") or {}).get("content")
            if content:
                yield content


def stream_generate(prompt, model=None, base_url=None, api_key=None, temperature=0.0, max_tokens=None):
    """后台线程拉流；首字或流式增量等待超过 120 秒才判定超时。"""
    events = queue.Queue()

    def worker():
        try:
            for chunk in _iter_sse(prompt, model, base_url, api_key, temperature, max_tokens):
                events.put(("delta", chunk))
            events.put(("done", None))
        except Exception as exc:
            events.put(("error", exc))

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    first = True
    while True:
        timeout = FIRST_TOKEN_TIMEOUT if first else IDLE_TIMEOUT
        try:
            kind, payload = events.get(timeout=timeout)
        except queue.Empty:
            stage = "首字" if first else "后续内容"
            raise TimeoutError(f"模型{stage}等待超过 {timeout} 秒")
        if kind == "delta":
            first = False
            yield payload
        elif kind == "done":
            return
        else:
            raise payload


def generate(prompt, **kwargs):
    return "".join(stream_generate(prompt, **kwargs))
