"""Optional LLM telemetry to Kestrel AI Control Center.

Off unless KESTREL_API_KEY is set and the client from requirements-telemetry.txt is installed.
Only the model name, token counts, latency and error class name are sent, never prompt,
document or answer text.
"""

import functools
import logging
import os
import threading
from typing import Any, Optional

logger = logging.getLogger(__name__)

PROVIDER = "gemini"
DEFAULT_APP_NAME = "docmind"

_lock = threading.Lock()
_kestrel: Optional[Any] = None


def get_kestrel() -> Optional[Any]:
    """Return the shared Kestrel client, or None when telemetry is not configured."""
    global _kestrel
    if not os.getenv("KESTREL_API_KEY", "").strip():
        return None
    with _lock:
        if _kestrel is None:
            try:
                from kestrel_client import KestrelClient
            except ImportError:
                logger.warning(
                    "KESTREL_API_KEY is set but kestrel-client is not installed; "
                    "run: pip install -r requirements-telemetry.txt"
                )
                return None
            _kestrel = KestrelClient(app_name=os.getenv("KESTREL_APP_NAME") or DEFAULT_APP_NAME)
    return _kestrel


def _embedded_text(contents: Any) -> str:
    items = contents if isinstance(contents, (list, tuple)) else [contents]
    return "".join(item for item in items if isinstance(item, str))


def instrument(client: Any) -> Any:
    """Report every generate_content and embed_content call made through this Gemini client.

    Each attempt is one event, so retries and failovers show up as they happen. API errors
    are recorded and re-raised unchanged; a telemetry problem never affects the call.
    """
    kestrel = get_kestrel()
    if kestrel is None:
        return client

    from kestrel_client import usage_from_gemini

    models = client.models
    generate = models.generate_content
    embed = models.embed_content

    @functools.wraps(generate)
    def generate_content(*args: Any, **kwargs: Any) -> Any:
        with kestrel.track(PROVIDER, kwargs.get("model", "unknown")) as call:
            response = generate(*args, **kwargs)
            try:
                usage = usage_from_gemini(response)
                if usage:
                    call.set_usage(*usage)
            except Exception:
                logger.debug("Could not read token usage from a response", exc_info=True)
            return response

    @functools.wraps(embed)
    def embed_content(*args: Any, **kwargs: Any) -> Any:
        with kestrel.track(PROVIDER, kwargs.get("model", "unknown")) as call:
            response = embed(*args, **kwargs)
            # The Gemini API reports no token count for embeddings, so this one is an estimate.
            try:
                call.set_estimated_usage(prompt_text=_embedded_text(kwargs.get("contents")))
            except Exception:
                logger.debug("Could not estimate embedding tokens", exc_info=True)
            return response

    models.generate_content = generate_content
    models.embed_content = embed_content
    return client
