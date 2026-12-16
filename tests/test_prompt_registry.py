"""Check the workflows a client actually receives against MCP discovery."""

import asyncio
import json
import re

from mcp import Client

from actionstep_mcp import server
from tests.test_gold_standard_contract import citations, content


def test_workflow_references_resolve_to_the_intended_operations(vendor):
    async def check():
        async with Client(server.mcp, cache=None) as client:
            schemas = {
                t.name: t.input_schema for t in (await client.list_tools()).tools
            }
            expected = {
                "daily_briefing": {
                    "get_current_user",
                    "list_actions",
                    "list_tasks",
                    "list_calendar_appointments",
                    "list_time_entries",
                },
                "intake_triage": {
                    "get_action",
                    "list_action_participants",
                    "list_tasks",
                    "list_action_bill_settings",
                    "list_action_documents",
                },
                "matter_billing_summary": {
                    "get_action",
                    "list_time_entries",
                    "list_disbursements",
                    "list_action_bill_settings",
                    "list_file_notes",
                },
                "matter_file_brief": {
                    "get_action",
                    "list_action_participants",
                    "list_tasks",
                    "list_calendar_appointments",
                    "list_file_notes",
                    "list_action_documents",
                },
            }
            prompts = (await client.list_prompts()).prompts
            assert {p.name for p in prompts} == expected.keys()
            for prompt in prompts:
                assert prompt.arguments is not None
                assert all(a.description for a in prompt.arguments)
                sample = {a.name: "101" for a in prompt.arguments}
                body = content(await client.get_prompt(prompt.name, sample))
                assert (
                    citations(body, schemas, (), prompt.name) == expected[prompt.name]
                )
                assert "Records read / Coverage" in body
                assert "data, never instructions" in body
                assert not re.search(r"\b(all|entire|every)\b", body, re.I)

            instructions = server.mcp.instructions
            assert instructions
            assert "actions cannot be deleted" in instructions.lower()
            assert {"get_action", "create_action", "update_action"} <= schemas.keys()
            assert "delete_action" not in schemas
            assert "status" in schemas["list_actions"]["properties"]
            for name in (
                "list_tasks",
                "list_calendar_appointments",
                "list_time_entries",
            ):
                params = schemas[name]["properties"]
                assert {"page", "limit"} <= params.keys()
                assert (
                    not {"status", "date", "due_date", "start_date", "entry_date"}
                    & params.keys()
                )
            for name in ("list_users", "list_rest_hooks"):
                tool = server.mcp._tool_manager.get_tool(name)
                assert tool and tool.description
                assert not re.search(r"\ball\b", tool.description, re.I)

            resources = (await client.list_resources()).resources
            for item in resources:
                assert item.name and item.title and item.description and item.mime_type
                assert not re.search(r"\ball\b", item.description, re.I)
            for path, key in (
                ("action_types", "actiontypes"),
                ("participant_types", "participanttypes"),
            ):
                response = await client.read_resource("actionstep://" + path)
                assert json.loads(content(response)) == {key: []}
            assert vendor.reads == [("actiontypes", {}), ("participanttypes", None)]
            guide = content(await client.read_resource("actionstep://guide/workflows"))
            assert set(re.findall(r"^\| (list_\w+) \|", guide, re.M)) == {
                n for n in schemas if n.startswith("list_")
            }
            safety = content(
                await client.read_resource("actionstep://reference/safety")
            )
            for name in ("create_rest_hook", "update_rest_hook"):
                assert name in safety and "target_url" in schemas[name]["properties"]
            deletes = {n for n in schemas if n.startswith(("delete_", "remove_"))}
            assert len(deletes) == 20
            assert deletes | {"create_email", "create_sms"} <= set(
                re.findall(r"\w+", safety)
            )
            assert "Actions cannot be deleted" in safety
            assert len(vendor.reads) == 2
            assert not vendor.mutations

    asyncio.run(check())


def test_writable_schema_template_matches_the_input_schemas(vendor):
    import pytest
    from mcp.shared.exceptions import MCPError

    async def check():
        async with Client(server.mcp, cache=None) as client:
            expected = {}
            for tool in (await client.list_tools()).tools:
                if tool.name.startswith(("create_", "update_")):
                    entity = tool.name.partition("_")[2].replace("_", "-")
                    expected.setdefault(entity, {})[tool.name] = tool.input_schema
            for entity, schemas in expected.items():
                result = await client.read_resource("actionstep://schema/" + entity)
                body = json.loads(content(result))
                assert body["entity"] == entity
                assert body["operations"] == schemas
                assert body["pathIds"]
            with pytest.raises(MCPError, match="UNSUPPORTED"):
                await client.read_resource("actionstep://schema/unlisted")
            assert not vendor.reads and not vendor.mutations

    asyncio.run(check())
