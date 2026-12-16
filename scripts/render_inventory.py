"""Refresh the README tables from the local MCP registry without vendor access."""

import asyncio
import os
from pathlib import Path


async def render(markdown: str) -> str:
    from actionstep_mcp.server import mcp

    tables = {
        "tools": ["| Tool | Effect | Purpose |", "| --- | --- | --- |"],
        "prompts": ["| Prompt | Arguments | Purpose |", "| --- | --- | --- |"],
        "resources": ["| Resource URI | Format | Purpose |", "| --- | --- | --- |"],
    }
    for tool in sorted(await mcp.list_tools(), key=lambda t: t.name):
        effect = "Read" if tool.annotations.read_only_hint else "Write"
        if tool.name.startswith(("delete_", "remove_")):
            effect = "Delete"
        purpose = tool.description.split(". ", 1)[0].rstrip(".") + "."
        tables["tools"].append(f"| `{tool.name}` | {effect} | {purpose} |")
    for prompt in await mcp.list_prompts():
        args = ", ".join(
            f"`{arg.name}`" + ("" if arg.required else " (optional)")
            for arg in prompt.arguments or []
        )
        tables["prompts"].append(f"| `{prompt.name}` | {args} | {prompt.description} |")
    resources = [*await mcp.list_resources(), *await mcp.list_resource_templates()]
    for item in resources:
        uri = item.uri if hasattr(item, "uri") else item.uri_template
        fmt = {"application/json": "JSON", "text/markdown": "Markdown"}[item.mime_type]
        tables["resources"].append(f"| `{uri}` | {fmt} | {item.description} |")
    for name, rows in tables.items():
        start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
        before, region = markdown.split(start)
        _, after = region.split(end)
        markdown = before + start + "\n\n" + "\n".join(rows) + "\n\n" + end + after
    return markdown


if __name__ == "__main__":
    os.environ.update(
        ACTIONSTEP_MCP_USE_KEYRING="0",
        ACTIONSTEP_CLIENT_ID="offline",
        ACTIONSTEP_CLIENT_SECRET="offline",
        ACTIONSTEP_API_ENDPOINT="https://offline.invalid",
    )
    path = Path(__file__).resolve().parents[1] / "README.md"
    path.write_text(
        asyncio.run(render(path.read_text(encoding="utf-8"))), encoding="utf-8"
    )
