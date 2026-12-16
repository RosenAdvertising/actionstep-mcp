"""Shared input types for the public Actionstep tools and prompts."""

from typing import Annotated, Literal

from pydantic import AfterValidator, BeforeValidator, Field

DEFAULT_LIMIT = 50
MAX_LIMIT = 200
FIRST_PAGE = 1

ListLimit = Annotated[
    int,
    Field(
        ge=1,
        le=MAX_LIMIT,
        description=f"Records per page. Default {DEFAULT_LIMIT}, maximum {MAX_LIMIT}.",
    ),
]
PageNumber = Annotated[
    int, Field(ge=FIRST_PAGE, description="Page number, starting at 1.")
]

ActionId = Annotated[str, Field(description="Matter ID from list_actions.")]
ActionTypeId = Annotated[
    str, Field(description="Matter type ID from list_action_types.")
]
ActivityId = Annotated[
    str, Field(description="Activity ID from list_time_record_activities.")
]
ApId = Annotated[str, Field(description="Link ID from list_action_participants.")]
ApptId = Annotated[
    str, Field(description="Appointment ID from list_calendar_appointments.")
]
UserId = Annotated[
    str, Field(description="User ID from list_users or get_current_user.")
]
AssocId = Annotated[
    str, Field(description="Association ID from list_email_associations.")
]
CrId = Annotated[
    str, Field(description="Relationship ID from list_contact_relationships.")
]
DcId = Annotated[str, Field(description="Collection ID from list_data_collections.")]
DisbursementId = Annotated[
    str, Field(description="Expense ID from list_disbursements.")
]
DocId = Annotated[str, Field(description="Document ID from list_contact_documents.")]
DocumentId = Annotated[
    str, Field(description="Document ID from list_action_documents.")
]
EmailId = Annotated[str, Field(description="Message ID from list_emails.")]
EntryId = Annotated[str, Field(description="Time entry ID from list_time_entries.")]
FieldId = Annotated[
    str, Field(description="Field ID from list_data_collection_fields.")
]
HookId = Annotated[str, Field(description="Subscription ID from list_rest_hooks.")]
NodeId = Annotated[
    str, Field(description="Target node ID from list_action_change_steps.")
]
ParticipantId = Annotated[str, Field(description="Contact ID from list_participants.")]
ParticipantTypeId = Annotated[
    str, Field(description="Role ID from list_participant_types.")
]
RateId = Annotated[str, Field(description="Billing rate ID from list_action_rates.")]
RelationshipTypeId = Annotated[
    str, Field(description="Type ID from list_participant_relationship_types.")
]
SettingsId = Annotated[
    str, Field(description="Settings ID from list_action_bill_settings.")
]
SmsId = Annotated[str, Field(description="Message ID from list_sms.")]
StepId = Annotated[str, Field(description="Workflow step ID from list_steps.")]
TaskId = Annotated[str, Field(description="Task ID from list_tasks.")]
ValueId = Annotated[
    str, Field(description="Value ID from list_data_collection_record_values.")
]
ActionFolderId = Annotated[
    str, Field(description="Folder ID from list_action_folders.")
]
ActionTypeFolderId = Annotated[
    str, Field(description="Folder ID from list_action_type_folders.")
]
ContactFolderId = Annotated[
    str, Field(description="Folder ID from list_contact_folders.")
]
ContactNoteId = Annotated[str, Field(description="Note ID from list_contact_notes.")]
FileNoteId = Annotated[str, Field(description="Note ID from list_file_notes.")]
ScratchNoteId = Annotated[str, Field(description="Note ID from list_scratch_notes.")]
TimeRecordId = Annotated[str, Field(description="Timer ID from list_time_records.")]
PhoneRecordId = Annotated[str, Field(description="Phone ID from list_phone_records.")]
CollectionRecordId = Annotated[
    str, Field(description="Record ID from list_data_collection_records.")
]
QuickCodeId = Annotated[str, Field(description="Code ID from list_quick_codes.")]
UtbmsCodeId = Annotated[
    str, Field(description="Billing code ID from list_utbms_codes.")
]

Amount = Annotated[
    float, Field(description="Expense unit price in the matter currency.")
]
BillingType = Annotated[
    str, Field(description="Billing method configured for the firm.")
]
Body = Annotated[str, Field(description="Email body text.")]
Code = Annotated[str, Field(description="Short code for the activity or billing item.")]
CodeType = Annotated[str, Field(description="Code category configured for the firm.")]
UtbmsType = Annotated[
    Literal["", "Task", "Activity", "Expense"],
    Field(description="Billing code category."),
]
CompanyName = Annotated[
    str, Field(description="Organisation name for a company contact.")
]
Completed = Annotated[
    bool,
    Field(description="Set true to mark the task done. False leaves it unchanged."),
]
Date = Annotated[str, Field(description="Entry date in YYYY-MM-DD format.")]
Description = Annotated[str, Field(description="Description of the item.")]
DueDate = Annotated[str, Field(description="Task due date in YYYY-MM-DD format.")]
DurationMinutes = Annotated[
    int, Field(description="Duration in whole minutes. Zero omits the field.")
]
Email = Annotated[str, Field(description="Participant email address.")]
End = Annotated[
    str, Field(description="Appointment end in ISO 8601 format with time zone.")
]
EndTimestamp = Annotated[
    str, Field(description="Timer end in YYYY-MM-DD HH:MM format, firm time.")
]
EventName = Annotated[
    str, Field(description="Actionstep event name such as TaskCreated.")
]
FirstName = Annotated[str, Field(description="Participant given name.")]
IsBillable = Annotated[
    Literal["", "true", "false"],
    BeforeValidator(lambda value: value.lower() if isinstance(value, str) else value),
    Field(description="Filter by billable status or leave blank."),
]
IsCompany = Annotated[
    bool, Field(description="True for an organisation, false for a person.")
]
LastName = Annotated[str, Field(description="Participant family name.")]
Location = Annotated[str, Field(description="Appointment location.")]
Message = Annotated[str, Field(description="SMS text for the recipient.")]
Name = Annotated[str, Field(description="Display name for the record.")]
Note = Annotated[str, Field(description="Text of the note.")]
NoteType = Annotated[
    str, Field(description="File note category configured for the firm.")
]
Notes = Annotated[str, Field(description="Work recorded during the timer session.")]
Number = Annotated[str, Field(description="Participant phone number.")]
PhoneType = Annotated[
    Literal["", "Mobile", "Work", "Home", "Fax"], Field(description="Phone category.")
]
Priority = Annotated[
    Literal["", "high", "normal", "low"],
    Field(description="Task priority or blank to omit."),
]
Rate = Annotated[float, Field(description="Billing rate in the matter currency.")]
Start = Annotated[
    str, Field(description="Appointment start in ISO 8601 format with time zone.")
]
StartTimestamp = Annotated[
    str, Field(description="Timer start in YYYY-MM-DD HH:MM format, firm time.")
]
NewStatus = Annotated[
    str, Field(description="New matter status supported by the workflow.")
]
Status = Annotated[
    Literal["", "open", "closed"],
    Field(description="Matter status or blank for either."),
]
Subject = Annotated[str, Field(description="Subject line or appointment title.")]
TargetUrl = Annotated[
    str,
    Field(description="Public HTTPS destination on an administrator-approved host."),
]
ToAddress = Annotated[str, Field(description="Recipient email address.")]
ToNumber = Annotated[str, Field(description="Recipient phone number in E.164 format.")]
Value = Annotated[str, Field(description="Text value for the collection field.")]


def _check_name(name: str) -> str:
    if not name.strip() or name in {".", ".."} or any(c in name for c in "/\\:\0"):
        raise ValueError("Use a single name without a path or URL.")
    return name


FileName = Annotated[
    str,
    AfterValidator(_check_name),
    Field(description="File name without a path or URL."),
]
FolderName = Annotated[
    str,
    AfterValidator(_check_name),
    Field(description="Folder name without a path or URL."),
]
