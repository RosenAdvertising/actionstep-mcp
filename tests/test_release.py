"""Cross-check the documentation and package against offline MCP discovery."""

import ast
import asyncio
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import shlex

from mcp import Client
from packaging.requirements import Requirement

from actionstep_mcp import __version__, server
from scripts.render_inventory import render
from tests.test_gold_standard_contract import content

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib


ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")


def test_shared_contract_checksum():
    data = (ROOT / "tests/test_gold_standard_contract.py").read_bytes()
    _, marker, body = data.partition(b"# ----- Shared contract below this line -----\n")
    assert marker and body.startswith(b"DIGESTS =")
    assert (
        sha256(body).hexdigest()
        == "7c350d7b9ab90aa163e6f971b3d1e1d46532f301ef8c30174afccd96fc092b1c"
    )


def test_version_and_environment_metadata():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    lock = tomllib.loads((ROOT / "uv.lock").read_text())
    locked = next(p for p in lock["package"] if p["name"] == project["name"])
    packages = {item["name"]: item["version"] for item in lock["package"]}
    bounds = {d["name"]: d["specifier"] for d in locked["metadata"]["requires-dist"]}
    for dependency in project["dependencies"]:
        requirement = Requirement(dependency)
        assert packages[requirement.name] in requirement.specifier
        assert (
            requirement.specifier
            == Requirement(requirement.name + bounds[requirement.name]).specifier
        )
    registry = json.loads((ROOT / "server.json").read_text())
    (package,) = registry["packages"]
    assert registry["name"] == "io.github.rosenadvertising/actionstep-mcp"
    assert package["identifier"] == project["name"] == server.mcp.name
    assert package["transport"] == {"type": "stdio"}
    assert project["scripts"]["actionstep-mcp"] == "actionstep_mcp.server:main"
    assert __version__ == server.mcp.version == project["version"] == locked["version"]
    assert __version__ == registry["version"] == package["version"]
    variables = {v["name"]: v for v in package["environmentVariables"]}
    example = (ROOT / ".env.example").read_text()
    assert variables.keys() == set(re.findall(r"^([A-Z_]+)=", example, re.M))
    configuration = README.split("### Configuration")[1].split("## Connect a client")[0]
    assert variables.keys() == set(
        re.findall(r"^\| `([A-Z_]+)` +\|", configuration, re.M)
    )
    assert variables["ACTIONSTEP_CLIENT_SECRET"]["isSecret"]
    for relative in re.findall(r"\]\((?!https?://)([^)]+)\)", README):
        assert (ROOT / relative).is_file()


def test_worked_read_replays_against_synthetic_action(vendor):
    assert "utm_campaign=actionstep-mcp" in README.splitlines()[0]
    assert README.splitlines()[-2].startswith(
        "Built and maintained by [Rosen Advertising]"
    )
    assert README.splitlines()[-1].startswith("Ask about hosting with [DataLink]")
    example = " ".join(README.split()[:150])
    request = re.search(r"```text (.*?) ```", example)
    result_json = re.search(r"```json (.*?) ```", example)
    assert request and result_json
    call = ast.parse(request[1], mode="eval").body
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    name = call.func.id
    assert name == "list_actions" and not call.args
    args = {}
    for kw in call.keywords:
        assert kw.arg is not None
        args[kw.arg] = ast.literal_eval(kw.value)
    expected = json.loads(result_json[1])
    vendor.rows["actions"] = [
        {"id": "101", "name": "Example lease review", "status": "open"}
    ]

    async def check():
        async with Client(server.mcp, cache=None) as client:
            response = await client.call_tool(name, args)
            assert not response.is_error
            assert json.loads(content(response)) == expected

    asyncio.run(check())
    assert vendor.reads == [("actions", {"status": "open", "page": 1, "pageSize": 2})]
    assert not vendor.mutations


def test_documented_client_commands_match():
    setup = README.split("## Connect a client")[1].split("## Verify")[0]
    blocks = re.findall(r"```\w+\n(.*?)\n```", setup, re.S)
    desktop, code, cursor, config = blocks
    command = json.loads(desktop)["mcpServers"]["actionstep"]
    assert command == json.loads(cursor)["mcpServers"]["actionstep"]
    assert command == tomllib.loads(config)["mcp_servers"]["actionstep"]
    assert shlex.split(code) == [
        "claude",
        "mcp",
        "add",
        "--transport",
        "stdio",
        "actionstep",
        "--",
        command["command"],
        *command["args"],
    ]
    assert command["args"] == [
        "run",
        "--locked",
        "--directory",
        "/absolute/path/to/actionstep-mcp",
        "actionstep-mcp",
    ]


def test_discovery_effects_and_readme_tables(vendor):
    async def check():
        assert await render(README) == README
        tools = await server.mcp.list_tools()
        counts = Counter()
        for tool in tools:
            assert tool.title and tool.description
            properties = tool.input_schema["properties"]
            assert "confirm" not in properties
            assert all(spec.get("description") for spec in properties.values())
            hints = tool.annotations
            assert hints is not None, tool.name
            assert hints.open_world_hint is True
            if tool.name.startswith(("get_", "list_")):
                counts["read"] += 1
                assert (
                    hints.read_only_hint
                    and not hints.destructive_hint
                    and hints.idempotent_hint
                )
            elif tool.name.startswith(("delete_", "remove_")):
                counts["delete"] += 1
                assert not hints.read_only_hint and hints.destructive_hint
            else:
                counts["write"] += 1
                assert not hints.read_only_hint
                overwrite = tool.name.startswith("update_")
                irreversible = tool.name in {
                    "create_email",
                    "create_sms",
                    "create_disbursement",
                    "create_time_entry",
                    "create_rest_hook",
                    "transition_action_step",
                }
                assert hints.destructive_hint == (overwrite or irreversible)
                assert hints.idempotent_hint == overwrite
        assert counts == {"read": 82, "write": 42, "delete": 20}
        assert "144 tools** (82 read · 42 write · 20 delete · 0 unavailable)" in README
        assert "4 prompts" in README and "6 fixed resources" in README
        assert not vendor.reads and not vendor.mutations

    asyncio.run(check())
