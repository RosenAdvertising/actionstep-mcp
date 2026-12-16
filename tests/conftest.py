"""Exercise the real MCP server with synthetic credentials and an offline transport."""

from contextlib import asynccontextmanager
import os
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import requests


TEST_ENV = {
    "ACTIONSTEP_MCP_USE_KEYRING": "0",
    "ACTIONSTEP_CLIENT_ID": "offline-test-client",
    "ACTIONSTEP_CLIENT_SECRET": "offline-test-secret",
    "ACTIONSTEP_API_ENDPOINT": "https://offline.invalid",
}
os.environ.update(TEST_ENV)


class OfflineVendor:
    """Serve wrapped Actionstep collections at the HTTP boundary."""

    def __init__(self):
        self.headers = {}
        self.reads = []
        self.mutations = []
        self.rows = {}
        self.failure = None
        self.marker = ""

    def request(self, method, url, *, params, json, timeout):
        path = url.split("/api/rest/")[1]
        if method not in {"GET", "HEAD"}:
            self.mutations.append((method, path, json))
            raise AssertionError("unexpected mutation")
        self.reads.append((path, params))
        params = params or {}
        page = params.get("page", 1)
        size = params.get("pageSize", 50)
        status = 200
        if self.failure and self.failure[:2] == (path, page):
            status = self.failure[2]
            if status == "timeout":
                raise requests.Timeout(self.marker)
        key = path.split("/")[0]
        rows = self.rows.get(key, [])
        data = {key: rows[(page - 1) * size : page * size]}
        if status != 200:
            data = {"detail": self.marker}
        return SimpleNamespace(
            status_code=status,
            content=b"fixture",
            headers={"Retry-After": "61"},
            json=lambda: data,
        )


@pytest.fixture
def vendor(monkeypatch):
    from actionstep_mcp import server

    transport = OfflineVendor()
    client = object.__new__(server.ActionstepClient)
    client.api_endpoint = TEST_ENV["ACTIONSTEP_API_ENDPOINT"]
    tokens = SimpleNamespace(access_token="synthetic", refresh=lambda: None)
    monkeypatch.setattr(client, "session", transport, raising=False)
    monkeypatch.setattr(client, "tm", tokens, raising=False)
    monkeypatch.setattr(server, "ActionstepClient", lambda: client)
    return transport


@pytest.fixture
def gold_adapter(vendor):
    from mcp import Client
    from mcp.types import TextContent
    from actionstep_mcp import server
    from actionstep_mcp.paging import tool_metadata

    @asynccontextmanager
    async def factory(contract):
        tools = await server.mcp.list_tools()
        samples = {
            tool.name: {key: "101" for key in tool.input_schema.get("required", [])}
            for tool in tools
            if tool.name.startswith(("list_", "get_"))
        }
        assert len(samples) == 82
        async with Client(server.mcp, mode="legacy", cache=None) as client:

            async def error_probe(code, marker):
                statuses = {
                    "AUTH_FAILED": 401,
                    "PERMISSION_DENIED": 403,
                    "NOT_FOUND": 404,
                    "VALIDATION_ERROR": 422,
                    "RATE_LIMITED": 429,
                    "UPSTREAM_ERROR": 500,
                    "TIMEOUT": "timeout",
                    "UNSUPPORTED": 501,
                }
                vendor.failure = ("actions/101", 1, statuses[code])
                vendor.marker = marker
                result = await client.call_tool("get_action", {"action_id": "101"})
                assert result.is_error and not vendor.mutations
                block = result.content[0]
                assert isinstance(block, TextContent)
                return block.text

            yield SimpleNamespace(
                server=server.mcp,
                client=client,
                tool_samples=samples,
                metadata={tool.name: tool_metadata(tool.name) for tool in tools},
                prompt_samples={
                    "daily_briefing": {"assignee_id": "11"},
                    "intake_triage": {"action_id": "101"},
                    "matter_file_brief": {"action_id": "101"},
                    "matter_billing_summary": {"action_id": "101"},
                },
                mutations=vendor.mutations,
                error_probe=error_probe,
                stdio="actionstep_mcp.server:main",
                stdio_env=TEST_ENV,
            )

    return factory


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
