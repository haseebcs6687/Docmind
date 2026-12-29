"""Pytest configuration and global fixtures for offline testing."""

import os
import socket
import pytest

# src.config reads these at import time, and load_dotenv() does not override what is already set.
# Giving them here makes the suite behave the same on a fresh clone and on a machine with a .env.
for _name, _value in {
    "GEMINI_API_KEY": "offline-test-key",
    "GEMINI_MODEL": "gemini-3.5-flash-lite",
    "GEMINI_FALLBACK_MODEL": "gemini-3.1-flash-lite",
    "GEMINI_EMBED_MODEL": "gemini-embedding-001",  # must match data/demo_index
    "DEMO_MODE": "false",
    "KESTREL_API_KEY": "",
}.items():
    os.environ.setdefault(_name, _value)

_real_connect = socket.socket.connect


def _blocked_connect(self, address):
    host = address[0] if isinstance(address, tuple) and len(address) > 0 else str(address)
    # Allow local connections (ChromaDB memory/local server or internal loopbacks)
    if host in ("127.0.0.1", "localhost", "::1", "0.0.0.0"):
        return _real_connect(self, address)
    raise RuntimeError(
        f"Network access is blocked in offline unit tests! Attempted connection to non-loopback address: {address}"
    )


@pytest.fixture(autouse=True)
def block_external_network(request, monkeypatch):
    """Autouse fixture that blocks real network calls to non-loopback addresses."""
    if "network" in request.keywords:
        return
    monkeypatch.setattr(socket.socket, "connect", _blocked_connect)
