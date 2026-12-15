"""Offline checks of the MCP decorators and served text, without importing the client."""

import ast
import re
import unittest
from pathlib import Path


SERVER = Path(__file__).resolve().parents[1] / "actionstep_mcp" / "server.py"
MODULE = ast.parse(SERVER.read_text(encoding="utf-8"))


def registered(kind):
    functions = {}
    for fn in MODULE.body:
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for dec in fn.decorator_list:
            if not isinstance(dec, ast.Call) or ast.unparse(dec.func) != f"mcp.{kind}":
                continue
            options = {kw.arg: kw.value for kw in dec.keywords}
            name = fn.name
            if kind == "resource":
                name = ast.literal_eval(dec.args[0])
            elif "name" in options:
                name = ast.literal_eval(options["name"])
            functions[name] = fn
    return functions


def served_text(fn):
    """Include docstrings and literal parts of formatted prompts, excluding decorators."""
    return "\n".join(
        node.value
        for statement in fn.body
        for node in ast.walk(statement)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    )


TOOLS = registered("tool")
SURFACES = {**registered("prompt"), **registered("resource")}
INSTRUCTIONS = next(
    ast.literal_eval(node.value)
    for node in ast.walk(MODULE)
    if isinstance(node, ast.keyword) and node.arg == "instructions"
)


def parameters(tool):
    args = TOOLS[tool].args
    return {arg.arg for arg in args.args + args.kwonlyargs}


class PromptRegistryTests(unittest.TestCase):
    def test_every_prompt_and_resource_references_registered_tools(self):
        expected = {
            "daily_briefing": {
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
            "actionstep://action_types": {"list_action_types"},
            "actionstep://participant_types": {"list_participant_types"},
            "actionstep://security-notes": {"create_rest_hook", "update_rest_hook"},
        }
        self.assertEqual(SURFACES.keys(), expected.keys())
        for name, fn in SURFACES.items():
            with self.subTest(name=name):
                text = served_text(fn)
                refs = set(re.findall(r"\b[a-z]\w*_\w+\b", text)) - {
                    "action_id", "target_url"
                }
                # The JSON resources call the corresponding list methods directly.
                refs.update(
                    node.attr
                    for node in ast.walk(fn)
                    if isinstance(node, ast.Attribute) and node.attr.startswith("list_")
                )
                self.assertEqual(refs, expected[name])
                self.assertLessEqual(refs, TOOLS.keys())
                for tool, field in re.findall(r"(\w+_\w+) with (\w+)=", text):
                    self.assertIn(field, parameters(tool))
                self.assertNotIn("SEC-E", text)
        for tool in expected["actionstep://security-notes"]:
            self.assertIn("target_url", parameters(tool))

    def test_briefing_pages_before_filtering_locally(self):
        text = " ".join(served_text(SURFACES["daily_briefing"]).lower().split())
        for phrase in (
            "page=1",
            "limit=200",
            "increment page",
            "short page",
            "before filtering",
            "partial coverage",
            "no status or date filters",
            "filter locally",
            "list_actions with status=open",
        ):
            self.assertIn(phrase, text)
        self.assertLessEqual({"page", "limit", "status"}, parameters("list_actions"))
        for tool, date, window in (
            ("list_tasks", "due date", "before today"),
            ("list_calendar_appointments", "start date", "today"),
            ("list_time_entries", "entry date", "last 7 days"),
        ):
            with self.subTest(tool=tool):
                args = parameters(tool)
                self.assertLessEqual({"page", "limit"}, args)
                unsupported = {"status", "date", date.replace(" ", "_")}
                self.assertFalse(unsupported & args)
                self.assertIn(f"call {tool} ", text)
                step = text.split(f"call {tool} ", 1)[1].split("call ", 1)[0]
                self.assertIn(date, step)
                self.assertIn(window, step)
                self.assertLessEqual(set(re.findall(r"(\w+)\s*=", step)), args)

    def test_instructions_reflect_matter_capabilities(self):
        self.assertNotIn("full access", INSTRUCTIONS.lower())
        self.assertIn("actions cannot be deleted", INSTRUCTIONS.lower())
        self.assertNotIn("SEC-E", INSTRUCTIONS)
        self.assertLessEqual(
            {"get_action", "create_action", "update_action"}, TOOLS.keys()
        )
        self.assertNotIn("delete_action", TOOLS)
