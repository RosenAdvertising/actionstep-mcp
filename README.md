<p align="center"><a href="https://rosenadvertising.com/datalink/?utm_source=github&utm_medium=readme-banner&utm_campaign=actionstep-mcp"><img src="https://image.rosenadvertising.com/datalink/readme-banner-v2.png" alt="Ask about hosting with DataLink by Rosen Advertising" width="100%"></a></p>

# Actionstep MCP server

## What it does

**Which matters are open?** A law firm can ask a Model Context Protocol (MCP) client to read the first page from Actionstep.

```text
list_actions(status="open", page=1, limit=2)
```

Synthetic result

```json
{
  "actions": [
    { "id": "101", "name": "Example lease review", "status": "open" }
  ],
  "meta": { "returned": 1, "requested_limit": 2, "has_more": false }
}
```

Use the returned matter ID to look up its tasks, people or expenses.

- Prepare a morning list of overdue work and today's appointments.
- Check a new matter for missing client roles, billing settings and documents.
- Hand off a matter with a summary of open work and recent notes.
- Review recorded time and expenses, with partial totals when a read stops early.

## Scope and limits

**144 tools** (82 read · 42 write · 20 delete · 0 unavailable) · **4 prompts** · **6 fixed resources** and **1 schema template**.

Actionstep calls matters _actions_ and contacts _participants_. You can read, create and update matters. **Actions cannot be deleted.** You can delete selected records and links, including tasks, time entries, expenses and participant assignments. The connected account's organisation, permissions and matter access determine which operations succeed.

Paged tools start at `page=1` with a default `limit=50` and a maximum of 200. Increase the page until a short page **before filtering** or the vendor's last page. When `has_more` is null on a full page, request `next_page` to check. Lists without page controls expose one vendor response with an unknown cap. Report how many records you read and label incomplete results partial.

Tasks, appointments, time entries and disbursements lack date and status filters. Filter locally in firm time. Page time and disbursements independently before adding amounts. If either read stops early, label both totals and any combined estimate **partial**. Keep currencies separate. Unread amounts are unknown.

This source version is 0.3.0 and uses the Python MCP SDK `>=2.3,<3`. Stdio is the default. Optional stateless Streamable HTTP supports MCP 2026-07-28 and earlier clients. The 0.2.0 package predates HTTP mode. Use the checkout for the features described here.

## Install

You need Python 3.10 or newer, [uv](https://docs.astral.sh/uv/), an MCP client and Actionstep OAuth developer credentials. Register `http://127.0.0.1:8769/callback` as the redirect URI.

```bash
git clone https://github.com/RosenAdvertising/actionstep-mcp.git
cd actionstep-mcp
uv sync --locked
uv run --locked actionstep-mcp-setup
```

Setup asks for the client ID and secret, opens the browser for authorization and listens locally on port 8769. It requests the `openid` scope and saves the organisation's API endpoint and OAuth tokens. Run setup as the same OS user who will start the server. The client snippets use that local profile.

### Configuration

Use [the environment example](.env.example) as a reference for server settings. Setup stores the first three values. Process environment variables override stored credentials. OAuth tokens come from setup even when you supply environment variables.

| Variable                               | Requirement or default | Source and purpose                                                              |
| -------------------------------------- | ---------------------- | ------------------------------------------------------------------------------- |
| `ACTIONSTEP_CLIENT_ID`                 | Required               | OAuth application ID from Actionstep.                                           |
| `ACTIONSTEP_CLIENT_SECRET`             | Required               | OAuth application secret from Actionstep.                                       |
| `ACTIONSTEP_API_ENDPOINT`              | Required               | Organisation endpoint from the OAuth response.                                  |
| `ACTIONSTEP_MCP_USE_KEYRING`           | `1`                    | Set to `0` on a headless host to use the file fallback.                         |
| `ACTIONSTEP_ALLOWED_DESTINATION_HOSTS` | Unset                  | Administrator-approved destination hosts for webhooks.                          |
| `ACTIONSTEP_MCP_TRANSPORT`             | `stdio`                | Set to `streamable-http` for HTTP mode.                                         |
| `ACTIONSTEP_MCP_HOST`                  | `127.0.0.1`            | HTTP bind address chosen by the operator.                                       |
| `PORT`                                 | `8080`                 | HTTP port number.                                                               |
| `ACTIONSTEP_MCP_ALLOWED_HOSTS`         | Required off loopback  | Comma-separated allowed Host headers, including ports, for the HTTP deployment. |
| `ACTIONSTEP_MCP_ALLOWED_ORIGINS`       | Unset                  | Comma-separated browser origins for the HTTP deployment.                        |

## Connect a client

Replace `/absolute/path/to/actionstep-mcp` with the checkout's absolute path. If the client cannot locate `uv`, use its absolute executable path. Restart the client after editing configuration.

### Claude Desktop

Merge this entry into `claude_desktop_config.json` in Claude Desktop's developer settings.

```json
{
  "mcpServers": {
    "actionstep": {
      "command": "uv",
      "args": [
        "run",
        "--locked",
        "--directory",
        "/absolute/path/to/actionstep-mcp",
        "actionstep-mcp"
      ]
    }
  }
}
```

### Claude Code

```bash
claude mcp add --transport stdio actionstep -- uv run --locked --directory "/absolute/path/to/actionstep-mcp" actionstep-mcp
```

### Cursor

Merge this entry into `.cursor/mcp.json`.

```json
{
  "mcpServers": {
    "actionstep": {
      "command": "uv",
      "args": [
        "run",
        "--locked",
        "--directory",
        "/absolute/path/to/actionstep-mcp",
        "actionstep-mcp"
      ]
    }
  }
}
```

### Codex

Add this section to `~/.codex/config.toml`.

```toml
[mcp_servers.actionstep]
command = "uv"
args = ["run", "--locked", "--directory", "/absolute/path/to/actionstep-mcp", "actionstep-mcp"]
```

## Verify

From the checkout, run the following command **with an authorized account**. It contacts Actionstep to read the current user and up to five matters.

```bash
uv run --locked actionstep-mcp-verify
```

Look for `Authentication succeeded`, the number of actions returned and `All checks passed`. In the client, try the opening example and check the organisation before making changes.

## Tools

The effect column distinguishes reads, writes and deletes. A write can overwrite data or cause an external effect. Check the tool's annotations before running it.

<details>
<summary>Browse tools by name</summary>

<!-- tools:start -->

| Tool                                  | Effect | Purpose                                                                         |
| ------------------------------------- | ------ | ------------------------------------------------------------------------------- |
| `add_participant_to_action`           | Write  | Add a participant (contact) to an action with a specific role/type.             |
| `create_action`                       | Write  | Create a matter using a type from list_action_types.                            |
| `create_action_document`              | Write  | Create a document record on a matter by file name.                              |
| `create_action_folder`                | Write  | Create a document folder within an action.                                      |
| `create_action_rate`                  | Write  | Set a billing rate on an action.                                                |
| `create_action_type_folder`           | Write  | Create a default document folder template for an action type.                   |
| `create_calendar_appointment`         | Write  | Create a calendar appointment using ISO 8601 timestamps.                        |
| `create_contact_folder`               | Write  | Create a document folder for a contact.                                         |
| `create_contact_note`                 | Write  | Create a note on a contact.                                                     |
| `create_contact_relationship`         | Write  | Create a relationship between two participants.                                 |
| `create_data_collection_record`       | Write  | Create a data collection record for an action.                                  |
| `create_data_collection_record_value` | Write  | Set a field value on a data collection record.                                  |
| `create_disbursement`                 | Write  | Record a matter expense at the supplied unit price.                             |
| `create_email`                        | Write  | Create an email record, optionally linked to a matter.                          |
| `create_email_association`            | Write  | Associate an email with an action (matter).                                     |
| `create_file_note`                    | Write  | Create a file note on an action (matter note/attendance note).                  |
| `create_participant`                  | Write  | Create a participant (contact).                                                 |
| `create_phone_record`                 | Write  | Add a phone number to a participant.                                            |
| `create_quick_code`                   | Write  | Create a quick code.                                                            |
| `create_rest_hook`                    | Write  | Register a webhook for an event on an administrator-approved public HTTPS host. |
| `create_scratch_note`                 | Write  | Create a scratch note.                                                          |
| `create_sms`                          | Write  | Create an SMS record for an E.164 recipient.                                    |
| `create_task`                         | Write  | Create a task with an optional due date, assignment and priority.               |
| `create_time_entry`                   | Write  | Record billable time on a matter.                                               |
| `create_time_record`                  | Write  | Create a timer record for a matter.                                             |
| `delete_action_document`              | Delete | Delete an action document by ID.                                                |
| `delete_action_folder`                | Delete | Delete an action folder by ID.                                                  |
| `delete_action_rate`                  | Delete | Delete an action billing rate.                                                  |
| `delete_action_type_folder`           | Delete | Delete an action type folder template.                                          |
| `delete_calendar_appointment`         | Delete | Delete a calendar appointment.                                                  |
| `delete_contact_document`             | Delete | Delete a contact document.                                                      |
| `delete_contact_folder`               | Delete | Delete a contact folder.                                                        |
| `delete_contact_note`                 | Delete | Delete a contact note.                                                          |
| `delete_disbursement`                 | Delete | Delete a disbursement.                                                          |
| `delete_email`                        | Delete | Delete an email record.                                                         |
| `delete_email_association`            | Delete | Remove an email-action association.                                             |
| `delete_file_note`                    | Delete | Delete a file note.                                                             |
| `delete_participant`                  | Delete | Delete a participant by ID.                                                     |
| `delete_phone_record`                 | Delete | Delete a phone record.                                                          |
| `delete_rest_hook`                    | Delete | Delete a webhook subscription.                                                  |
| `delete_scratch_note`                 | Delete | Delete a scratch note.                                                          |
| `delete_task`                         | Delete | Delete a task by ID.                                                            |
| `delete_time_entry`                   | Delete | Delete a time entry.                                                            |
| `delete_time_record`                  | Delete | Delete a time record.                                                           |
| `get_action`                          | Read   | Get an action (matter) by ID.                                                   |
| `get_action_bill_settings`            | Read   | Get billing settings by ID.                                                     |
| `get_action_document`                 | Read   | Get an action document by ID.                                                   |
| `get_action_folder`                   | Read   | Get an action folder by ID.                                                     |
| `get_action_participant`              | Read   | Get an action participant record by ID.                                         |
| `get_action_rate`                     | Read   | Get an action billing rate by ID.                                               |
| `get_action_type`                     | Read   | Get an action type by ID.                                                       |
| `get_action_type_folder`              | Read   | Get an action type folder by ID.                                                |
| `get_calendar_appointment`            | Read   | Get a calendar appointment by ID.                                               |
| `get_contact_document`                | Read   | Get a contact document by ID.                                                   |
| `get_contact_note`                    | Read   | Get a contact note by ID.                                                       |
| `get_contact_relationship`            | Read   | Get a contact relationship by ID.                                               |
| `get_current_user`                    | Read   | Get the currently authenticated user's profile.                                 |
| `get_data_collection`                 | Read   | Get a data collection schema by ID.                                             |
| `get_data_collection_record`          | Read   | Get a data collection record by ID.                                             |
| `get_disbursement`                    | Read   | Get a disbursement by ID.                                                       |
| `get_email`                           | Read   | Get an email by ID.                                                             |
| `get_file_note`                       | Read   | Get a file note by ID.                                                          |
| `get_participant`                     | Read   | Get a participant (contact) by ID.                                              |
| `get_participant_type`                | Read   | Get a participant type by ID.                                                   |
| `get_phone_record`                    | Read   | Get a phone record by ID.                                                       |
| `get_quick_code`                      | Read   | Get a quick code by ID.                                                         |
| `get_rest_hook`                       | Read   | Get a webhook subscription by ID.                                               |
| `get_scratch_note`                    | Read   | Get a scratch note by ID.                                                       |
| `get_sms`                             | Read   | Get an SMS record by ID.                                                        |
| `get_step`                            | Read   | Get a workflow step by ID.                                                      |
| `get_task`                            | Read   | Get a task by ID.                                                               |
| `get_time_entry`                      | Read   | Get a time entry by ID.                                                         |
| `get_time_record`                     | Read   | Get a time record by ID.                                                        |
| `get_time_record_activity`            | Read   | Get a time record activity by ID.                                               |
| `get_user`                            | Read   | Get a user by ID.                                                               |
| `get_utbms_code`                      | Read   | Get a UTBMS code by ID.                                                         |
| `list_action_bill_settings`           | Read   | List billing settings for actions.                                              |
| `list_action_change_steps`            | Read   | List available step transitions for an action.                                  |
| `list_action_documents`               | Read   | List documents attached to actions.                                             |
| `list_action_folders`                 | Read   | List document folders for actions.                                              |
| `list_action_participants`            | Read   | List participants (clients/contacts) on actions.                                |
| `list_action_permissions`             | Read   | List access permissions on actions.                                             |
| `list_action_rates`                   | Read   | List billing rates set on actions.                                              |
| `list_action_type_folders`            | Read   | List default document folders for an action type.                               |
| `list_action_types`                   | Read   | List matter types by billable status.                                           |
| `list_actions`                        | Read   | List one page of matters by action type or status.                              |
| `list_billing_preferences`            | Read   | Get billing preferences for this organisation.                                  |
| `list_calendar_appointments`          | Read   | List appointments by matter.                                                    |
| `list_contact_documents`              | Read   | List documents attached to a contact.                                           |
| `list_contact_folders`                | Read   | List document folders for a contact.                                            |
| `list_contact_notes`                  | Read   | List notes on a contact.                                                        |
| `list_contact_relationships`          | Read   | List relationships between participants.                                        |
| `list_countries`                      | Read   | List available countries (for address fields).                                  |
| `list_currencies`                     | Read   | List available currencies.                                                      |
| `list_data_collection_fields`         | Read   | List fields in a data collection schema.                                        |
| `list_data_collection_record_values`  | Read   | List field values for a data collection record.                                 |
| `list_data_collection_records`        | Read   | List records by collection or matter.                                           |
| `list_data_collections`               | Read   | List data collection schemas configured for this organisation.                  |
| `list_disbursements`                  | Read   | List expenses by matter.                                                        |
| `list_divisions`                      | Read   | List divisions within this organisation.                                        |
| `list_document_templates`             | Read   | List document templates available for generating documents.                     |
| `list_email_associations`             | Read   | List action associations for emails.                                            |
| `list_emails`                         | Read   | List one page of emails.                                                        |
| `list_file_notes`                     | Read   | List one page of file notes (case notes/attendance notes) on actions.           |
| `list_participant_relationship_types` | Read   | List relationship types between participants.                                   |
| `list_participant_types`              | Read   | List participant roles such as client, opposing party or witness.               |
| `list_participants`                   | Read   | List one page of participants (contacts).                                       |
| `list_phone_records`                  | Read   | List one page of phone numbers for participants.                                |
| `list_quick_codes`                    | Read   | List quick codes for activities and billing items.                              |
| `list_rates`                          | Read   | List billing rates configured for this organisation.                            |
| `list_rest_hooks`                     | Read   | List webhook subscriptions returned in one response.                            |
| `list_roles`                          | Read   | List system roles.                                                              |
| `list_scratch_notes`                  | Read   | List one page of scratch notes (quick personal notes).                          |
| `list_settings`                       | Read   | Get system settings for this organisation.                                      |
| `list_sms`                            | Read   | List one page of SMS messages.                                                  |
| `list_step_tasks`                     | Read   | List tasks associated with a workflow step.                                     |
| `list_steps`                          | Read   | List workflow steps for an action type.                                         |
| `list_tags`                           | Read   | List tags available in this organisation.                                       |
| `list_task_templates`                 | Read   | List task templates.                                                            |
| `list_tasks`                          | Read   | List tasks by matter or assignee.                                               |
| `list_tax_codes`                      | Read   | List tax codes configured for this organisation.                                |
| `list_time_entries`                   | Read   | List time entries by matter.                                                    |
| `list_time_record_activities`         | Read   | List time record activity codes (billing categories).                           |
| `list_time_records`                   | Read   | List one page of time records (timer sessions).                                 |
| `list_users`                          | Read   | List users returned by the organisation in one response.                        |
| `list_utbms_codes`                    | Read   | List UTBMS billing codes by category.                                           |
| `remove_participant_from_action`      | Delete | Remove a participant from an action.                                            |
| `transition_action_step`              | Write  | Advance a matter to a workflow step.                                            |
| `update_action`                       | Write  | Update an action's name, status, or assignment.                                 |
| `update_action_bill_settings`         | Write  | Update billing settings for an action.                                          |
| `update_action_folder`                | Write  | Rename an action folder.                                                        |
| `update_action_rate`                  | Write  | Update a billing rate on an action.                                             |
| `update_calendar_appointment`         | Write  | Update a calendar appointment.                                                  |
| `update_contact_note`                 | Write  | Update a contact note.                                                          |
| `update_data_collection_record_value` | Write  | Update a data collection field value.                                           |
| `update_disbursement`                 | Write  | Update a disbursement.                                                          |
| `update_file_note`                    | Write  | Update a file note.                                                             |
| `update_participant`                  | Write  | Update a participant's details.                                                 |
| `update_phone_record`                 | Write  | Update a phone record.                                                          |
| `update_rest_hook`                    | Write  | Change a webhook event or its approved HTTPS destination.                       |
| `update_scratch_note`                 | Write  | Update a scratch note.                                                          |
| `update_task`                         | Write  | Update a task.                                                                  |
| `update_time_entry`                   | Write  | Update a time entry.                                                            |
| `update_time_record`                  | Write  | Update a time record.                                                           |

<!-- tools:end -->

</details>

## Prompts

These workflows guide the client through reads and local calculations. Each asks for a record count and a coverage assessment.

<!-- prompts:start -->

| Prompt                   | Arguments                | Purpose                                                                                      |
| ------------------------ | ------------------------ | -------------------------------------------------------------------------------------------- |
| `daily_briefing`         | `assignee_id` (optional) | Brief an attorney on pending tasks, today's appointments and recent unbilled time.           |
| `intake_triage`          | `action_id`              | Give intake staff a checklist of client roles, tasks, billing setup and documents to verify. |
| `matter_file_brief`      | `action_id`              | Summarize a matter's people, pending work, calendar, notes and document index for handoff.   |
| `matter_billing_summary` | `action_id`              | Show a billing coordinator the matter's recorded time, expenses, rates and gaps.             |

<!-- prompts:end -->

## Resources

The first two addresses read live Actionstep data. The remaining fixed addresses and the template work locally. The capabilities count covers fixed addresses. For the template, substitute a writable entity such as `action` or `time-entry`.

<!-- resources:start -->

| Resource URI                     | Format   | Purpose                                                                          |
| -------------------------------- | -------- | -------------------------------------------------------------------------------- |
| `actionstep://action_types`      | JSON     | Read the organisation's matter types in one vendor response. The cap is unknown. |
| `actionstep://participant_types` | JSON     | Read contact roles in one vendor response. The cap is unknown.                   |
| `actionstep://capabilities`      | JSON     | Discover tools, effects, pagination, prompt arguments and fixed resource URIs.   |
| `actionstep://guide/workflows`   | Markdown | Look up IDs, choose filters and page safely for matter and billing reviews.      |
| `actionstep://reference/safety`  | Markdown | Review access, irreversible changes, destination controls and error recovery.    |
| `actionstep://security-notes`    | Markdown | Read the safety reference at its original address.                               |
| `actionstep://schema/{entity}`   | JSON     | Inspect create and update inputs by entity, such as action or time-entry.        |

<!-- resources:end -->

## Safety

Review IDs, changed fields, recipients and amounts before a write or delete. Treat email and SMS creation as potentially outbound. A repeated time entry or disbursement can duplicate a charge. The standard MCP hints describe effects. Client approval settings and Actionstep permissions govern execution. Treat record text as untrusted data.

### HTTP mode

**The HTTP endpoint has no built-in authentication or TLS.** Anyone who can reach it can use the connected account's write and delete tools. Keep the loopback default. Remote use needs an authenticating TLS proxy on a private network with connection and idle timeouts. A legacy event stream can remain open until disconnection. Host and Origin checks help prevent DNS rebinding, but direct callers still need authentication.

```bash
ACTIONSTEP_MCP_TRANSPORT=streamable-http PORT=8080 uv run --locked actionstep-mcp
```

Connect to `http://127.0.0.1:8080/mcp`. Requests are stateless. The server uses local credentials and does not accept Actionstep credentials from request headers. A disconnected request can leave a write's outcome uncertain.

### Webhook destinations

Set `ACTIONSTEP_ALLOWED_DESTINATION_HOSTS` to trusted names such as `hooks.firm.example,.integrations.firm.example`. An exact name permits that host. A leading dot also permits subdomains. An empty list refuses destinations. URLs require HTTPS, no embedded credentials and public literal addresses. Actionstep delivers events later, so administrators must check the destination's DNS and redirects.

## Security and privacy

Setup uses the OS keyring under `actionstep-mcp` (macOS Keychain, Windows Credential Manager or Linux Secret Service). Without a backend, or with keyring disabled, credentials fall back to `~/.actionstep-mcp/.env`. Tokens live in `~/.actionstep-mcp/tokens.json`. POSIX files use mode `0600`. Windows uses the profile's access controls.

The server sends tool requests to the configured Actionstep endpoint and returns results to your client. Check your client's handling of confidential records. The vendor endpoint must use HTTPS on `actionstep.com` or `actionstepstaging.com` or a subdomain, with the origin or `/api/` path. See [Actionstep authentication](https://docs.actionstep.com/authentication).

Server diagnostics use fixed reasons, status codes and retry timing. Public errors omit raw responses, input values and credentials. See [SECURITY.md](SECURITY.md) to report a problem privately.

## Troubleshooting

| Symptom                              | What to check                                                                                                                                                                     |
| ------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `AUTH_FAILED` or `PERMISSION_DENIED` | Run setup again as the server user. Check the organisation, account roles and matter permissions.                                                                                 |
| Server missing from the client       | Verify the absolute checkout path, the path to `uv` and the client configuration. Restart the client.                                                                             |
| `RATE_LIMITED`                       | Wait the indicated interval. The server honors Retry-After, defaulting to 10 seconds, with up to three retries and a 60-second wait budget per call.                              |
| JSON parse or unexpected token error | Start `actionstep-mcp` directly over stdio. Keep setup, verification and shell output out of the protocol stream.                                                                 |
| HTTP connection fails                | Check transport, host, integer port, `/mcp` path and allowed Host and Origin values.                                                                                              |
| `NOT_FOUND` or `VALIDATION_ERROR`    | Repeat the ID lookup and check required fields, allowed values and paging bounds.                                                                                                 |
| `TIMEOUT` or `UPSTREAM_ERROR`        | Requests time out after 30 seconds. Check whether a write succeeded before retrying. The server refreshes authorization once on 401 and does not retry timeouts or 5xx responses. |
| `UNSUPPORTED`                        | Check the operations in discovery or use the Actionstep interface.                                                                                                                |

## Development

The tests use synthetic responses and run offline. Refresh the tables after changing discovery. Run Ruff if installed.

```bash
uv sync --locked
uv run --locked python -m scripts.render_inventory
uv run --locked pytest -q tests/test_gold_standard_contract.py
uv run --locked pytest -q
ruff check .
```

See the [changelog](CHANGELOG.md) for release notes.

## License

[MIT](LICENSE)

Built and maintained by [Rosen Advertising](https://rosenadvertising.com/).<br>
Ask about hosting with [DataLink](https://rosenadvertising.com/datalink/?utm_source=github&utm_medium=readme-footer&utm_campaign=actionstep-mcp).
