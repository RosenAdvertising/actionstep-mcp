"""Paging declarations and response metadata for Actionstep collections."""

import json

from .fields import DEFAULT_LIMIT, FIRST_PAGE, MAX_LIMIT

# PG-A has the workflow filter. PG-B requires additional local filtering.
# Other list endpoints expose one response with an unknown vendor cap (PG-D).
PAGED = {
    "list_actions": "PG-A",
    "list_participants": "PG-B",
    "list_phone_records": "PG-A",
    "list_tasks": "PG-B",
    "list_file_notes": "PG-B",
    "list_scratch_notes": "PG-B",
    "list_time_records": "PG-B",
    "list_time_entries": "PG-B",
    "list_disbursements": "PG-B",
    "list_calendar_appointments": "PG-B",
    "list_emails": "PG-B",
    "list_sms": "PG-B",
}


def _group(name: str) -> str:
    entity = name.partition("_")[2]
    if entity.startswith(
        (
            "action_rate",
            "action_bill",
            "time_",
            "disbursement",
            "billing",
            "rate",
            "tax_",
            "utbms_",
            "quick_code",
        )
    ):
        return "billing"
    if entity.startswith(("action", "step")) or entity.endswith("_action"):
        return "matters"
    if entity.startswith(("participant", "contact", "phone")):
        return "contacts"
    if entity.startswith(("task", "calendar")):
        return "schedule"
    if entity.startswith(("file_note", "scratch_note", "email", "sms")):
        return "communications"
    if entity.startswith("data_collection"):
        return "forms"
    if entity.startswith("rest_hook"):
        return "webhooks"
    return "reference"


def tool_metadata(name: str) -> dict:
    paging = None
    if name.startswith("list_"):
        paging = {"class": PAGED.get(name, "PG-D"), "parameters": {}}
        if name in PAGED:
            paging["parameters"] = {
                "limit": {"default": DEFAULT_LIMIT, "maximum": MAX_LIMIT},
                "page": {"default": FIRST_PAGE},
            }
    return {"group": _group(name), "pagination": paging}


def list_json(
    data, key: str, *, page: int | None = None, limit: int | None = None
) -> str:
    """Keep the vendor envelope and count raw rows before any local filtering."""
    if isinstance(data, list):
        data = {key: data}
    if not isinstance(data, dict) or key not in data:
        # A missing collection is not evidence that a page was empty.
        raise RuntimeError("Missing collection in Actionstep response")
    rows = data[key]
    if not isinstance(rows, (dict, list)) or (
        page is not None and not isinstance(rows, list)
    ):
        raise RuntimeError("Invalid collection rows")
    returned = len(rows) if isinstance(rows, list) else int(bool(rows))
    meta = dict(data.get("meta") or {})
    more = None
    if page is not None and limit is not None:
        # Actionstep can supply per-collection bounds alongside the raw rows.
        paging = meta.get("paging", {})
        bounds = paging.get(key, paging) if isinstance(paging, dict) else {}
        if not isinstance(bounds, dict):
            raise RuntimeError("Invalid collection paging")
        pages = bounds.get("totalPages", meta.get("totalPages", data.get("totalPages")))
        if isinstance(pages, str) and pages.isdecimal():
            pages = int(pages)
        if type(pages) is int and pages >= 0:
            more = page < pages
        elif returned < limit:
            more = False
        # A full page alone cannot establish that another record exists.
        if more is not False:
            meta["next_page"] = page + 1
    meta.update(returned=returned, requested_limit=limit, has_more=more)
    return json.dumps({**data, "meta": meta}, indent=2)
