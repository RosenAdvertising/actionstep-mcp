"""Replay list calls from the rendered prompts without calling Actionstep."""

import ast
import asyncio
from datetime import date, timedelta
from decimal import Decimal
import json
import re

import pytest
from mcp import Client

from actionstep_mcp import server
from tests.test_gold_standard_contract import content


async def read_pages(client, prompt, name, identifier):
    """Act as a host using the prompt's named arguments and raw page boundary."""
    match = re.search(rf"\b{name}\(([^)]*)\)", prompt)
    assert match, name
    args = re.sub(r"<(?:user|matter) ID>", repr(identifier), match[1])
    call = ast.parse(f"{name}({args})", mode="eval").body
    assert isinstance(call, ast.Call)
    kwargs = {k.arg: ast.literal_eval(k.value) for k in call.keywords}
    assert (kwargs["page"], kwargs["limit"]) == (1, 200)
    assert "Increment page by one until a short page" in prompt
    assert "before filtering" in prompt and "partial coverage" in prompt
    rows = []
    while kwargs["page"] <= 3:
        response = await client.call_tool(name, kwargs)
        if response.is_error:
            assert content(response).startswith("UPSTREAM_ERROR:")
            return rows, "partial"
        data = json.loads(content(response))
        key = name.removeprefix("list_").replace("_", "")
        batch = data[key]
        rows.extend(batch)
        meta = data["meta"]
        assert meta["returned"] == len(batch)
        assert meta["requested_limit"] == kwargs["limit"]
        if len(batch) < kwargs["limit"]:
            assert meta["has_more"] is False
            return rows, "complete"
        assert meta["has_more"] is None
        assert meta["next_page"] == kwargs["page"] + 1
        kwargs["page"] = meta["next_page"]
    raise AssertionError("Paging did not terminate")


def test_daily_briefing_filters_locally_after_paging(vendor):
    today = date(2026, 12, 16)
    vendor.rows = {
        "users": [{"id": "11"}],
        "tasks": [
            {"id": i, "status": "done", "dueDate": "2026-12-16"} for i in range(200)
        ]
        + [{"id": 200, "status": "pending", "dueDate": "2026-12-15"}],
        "calendarappointments": [
            {"id": i, "startTimestamp": "2026-12-17T09:00:00+07:00"} for i in range(200)
        ]
        + [{"id": 200, "startTimestamp": "2026-12-16T10:00:00+07:00"}],
        "timeentries": [
            {"id": i, "date": "2026-12-09", "billed": False} for i in range(200)
        ]
        + [{"id": 200, "date": "2026-12-10", "billed": False}],
    }

    async def check():
        async with Client(server.mcp, cache=None) as client:
            prompt = content(await client.get_prompt("daily_briefing", {}))
            assert "get_current_user() if the assignee ID is blank" in prompt
            assert "no status or date filters" in prompt
            assert "firm's time zone" in prompt
            user = json.loads(content(await client.call_tool("get_current_user", {})))[
                "users"
            ][0]["id"]
            filters = {
                "list_tasks": (
                    "due date",
                    "before today",
                    lambda r: (
                        r["status"] == "pending"
                        and date.fromisoformat(r["dueDate"]) < today
                    ),
                ),
                "list_calendar_appointments": (
                    "start date",
                    "today",
                    lambda r: date.fromisoformat(r["startTimestamp"][:10]) == today,
                ),
                "list_time_entries": (
                    "entry date",
                    "last 7 days",
                    lambda r: (
                        not r["billed"]
                        and today - timedelta(days=6)
                        <= date.fromisoformat(r["date"])
                        <= today
                    ),
                ),
            }
            for name, (field, window, keep) in filters.items():
                step = prompt.split(f"Call {name}(", 1)[1].split("Call ", 1)[0]
                assert "Filter locally" in step and field in step and window in step
                rows, coverage = await read_pages(client, prompt, name, user)
                assert len(rows) == 201 and coverage == "complete"
                assert [r["id"] for r in rows if keep(r)] == [200]
                expected = {"assignee": user} if name == "list_tasks" else {}
                assert [p for _, p in vendor.reads[-2:]] == [
                    {"page": page, "pageSize": 200, **expected} for page in (1, 2)
                ]
            assert not vendor.mutations

    asyncio.run(check())


@pytest.mark.parametrize("interrupted", [None, "timeentries", "disbursements"])
def test_billing_pages_separately_and_requires_partial_totals(vendor, interrupted):
    vendor.rows = {
        "timeentries": [{"id": i, "durationMinutes": 15} for i in range(201)],
        "disbursements": [
            {"id": i, "unitPrice": "1.25", "quantity": 1} for i in range(201)
        ],
    }
    if interrupted:
        vendor.failure = (interrupted, 2, 503)

    async def check():
        async with Client(server.mcp, cache=None) as client:
            result = await client.get_prompt(
                "matter_billing_summary", {"action_id": "101"}
            )
            prompt = content(result)
            assert "webhook" not in prompt.lower()
            assert "after paging" in prompt
            assert "Filter by date and billing status locally" in prompt
            time, time_status = await read_pages(
                client, prompt, "list_time_entries", "101"
            )
            costs, costs_status = await read_pages(
                client, prompt, "list_disbursements", "101"
            )
            minutes = sum(r["durationMinutes"] for r in time)
            expenses = sum(Decimal(r["unitPrice"]) * r["quantity"] for r in costs)
            assert minutes == (3000 if interrupted == "timeentries" else 3015)
            assert expenses == (
                Decimal("250.00")
                if interrupted == "disbursements"
                else Decimal("251.25")
            )
            assert vendor.reads == [
                (key, {"action": "101", "page": page, "pageSize": 200})
                for key in ("timeentries", "disbursements")
                for page in (1, 2)
            ]
            assert not vendor.mutations
            if interrupted:
                assert [time_status, costs_status].count("partial") == 1
                coverage, output = prompt.split("Coverage\n", 1)[1].split("Output\n", 1)
                assert (
                    'label both subtotals and any combined estimate\n"Partial totals"'
                    in coverage
                )
                assert "Never substitute zero" in coverage
                assert "Show partial totals beside the amounts" in output
                assert "last successful page" in coverage
            else:
                assert time_status == costs_status == "complete"

    asyncio.run(check())
