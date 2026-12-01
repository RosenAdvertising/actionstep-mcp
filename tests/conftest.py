"""Keep offline tests isolated from real Actionstep credential stores."""

from __future__ import annotations

import os
from unittest.mock import Mock

import pytest


os.environ["ACTIONSTEP_MCP_USE_KEYRING"] = "0"
os.environ["ACTIONSTEP_CLIENT_ID"] = "offline-test-client"
os.environ["ACTIONSTEP_CLIENT_SECRET"] = "offline-test-secret"
os.environ["ACTIONSTEP_API_ENDPOINT"] = "https://offline.invalid"


@pytest.fixture
def api(monkeypatch):
    from actionstep_mcp import client, server

    monkeypatch.setenv(
        "ACTIONSTEP_ALLOWED_DESTINATION_HOSTS",
        ".example.com,8.8.8.8,2606:4700:4700::1111",
    )
    instance = object.__new__(client.ActionstepClient)
    instance.post = Mock(return_value={"ok": True})
    instance.put = Mock(return_value={"ok": True})
    monkeypatch.setattr(server, "ActionstepClient", lambda: instance)
    return instance
