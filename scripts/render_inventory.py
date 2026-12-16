"""Refresh the README tables from the local MCP registry without vendor access."""

import asyncio
import os
from pathlib import Path


def _table(rows: list[tuple[str, str, str]]) -> str:
    """Match Prettier's column padding so refreshing the inventory is stable."""
    widths = [max(3, *map(len, column)) for column in zip(*rows)]
    lines = [
        "| " + " | ".join(cell.ljust(w) for cell, w in zip(row, widths)) + " |"
        for row in rows
    ]
    lines.insert(1, "| " + " | ".join("-" * w for w in widths) + " |")
    return "\n".join(lines)


async def render(markdown: str) -> str:
    from actionstep_mcp.server import mcp

    tables = {
        "tools": [("Tool", "Effect", "Purpose")],
        "prompts": [("Prompt", "Arguments", "Purpose")],
        "resources": [("Resource URI", "Format", "Purpose")],
    }
    for tool in sorted(await mcp.list_tools(), key=lambda t: t.name):
        if tool.annotations is None or not tool.description:
            raise ValueError(f"Missing annotations or description for {tool.name}")
        effect = "Read" if tool.annotations.read_only_hint else "Write"
        if tool.name.startswith(("delete_", "remove_")):
            effect = "Delete"
        purpose = tool.description.split(". ", 1)[0].rstrip(".") + "."
        tables["tools"].append((f"`{tool.name}`", effect, purpose))
    for prompt in await mcp.list_prompts():
        if not prompt.description:
            raise ValueError(f"Missing description for {prompt.name}")
        args = ", ".join(
            f"`{arg.name}`" + ("" if arg.required else " (optional)")
            for arg in prompt.arguments or []
        )
        tables["prompts"].append((f"`{prompt.name}`", args, prompt.description))
    resources = [*await mcp.list_resources(), *await mcp.list_resource_templates()]
    for item in resources:
        uri = item.uri if hasattr(item, "uri") else item.uri_template
        if not item.mime_type or not item.description:
            raise ValueError(f"Missing format or description for {uri}")
        fmt = {"application/json": "JSON", "text/markdown": "Markdown"}[item.mime_type]
        tables["resources"].append((f"`{uri}`", fmt, item.description))
    for name, rows in tables.items():
        start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
        before, region = markdown.split(start)
        _, after = region.split(end)
        markdown = before + start + "\n\n" + _table(rows) + "\n\n" + end + after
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
