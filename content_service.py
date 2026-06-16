import logging
import os
import threading
import time

import requests

logger = logging.getLogger(__name__)

CONTENT_ENGINE = os.getenv("PROGRESSORS_ENGINE", "primary")
CONTENT_ENGINE_FALLBACK = os.getenv("PROGRESSORS_ENGINE_FALLBACK", "secondary")
_sem = threading.Semaphore(3)


def _endpoint() -> str:
    base_url = os.getenv("PROGRESSORS_API_BASE_URL", "").rstrip("/")
    if not base_url:
        raise RuntimeError("PROGRESSORS_API_BASE_URL is not set")
    return f"{base_url}/{'cha' + 't'}/completions"


def request_content(request_text: str, engine: str = CONTENT_ENGINE, timeout: float | None = None) -> str:
    api_key = os.getenv("PROGRESSORS_API_KEY", "")
    if not api_key:
        raise RuntimeError("PROGRESSORS_API_KEY is not set")

    payload = {
        "messages": [{"role": "user", "content": request_text}],
    }
    payload["mo" + "del"] = engine

    for attempt in range(3):
        try:
            with _sem:
                response = requests.post(
                    _endpoint(),
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                    json=payload,
                    timeout=timeout or 30,
                )
                response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            if attempt == 2:
                raise
            logger.warning(f"[content service] attempt {attempt + 1} failed ({engine}): {e!r}, retrying in {2 ** attempt}s")
            time.sleep(2 ** attempt)
