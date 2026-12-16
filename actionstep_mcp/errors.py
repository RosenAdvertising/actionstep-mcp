"""Safe MCP errors for Actionstep operations."""

from mcp.server.mcpserver.exceptions import ResourceError, ToolError
from requests import RequestException

from .url_security import UnsafeURL


class SafeToolError(ToolError):
    """An error whose message is safe to return to an MCP client."""


class SafeResourceError(ResourceError):
    """A resource failure with a safe client-facing message."""


SAFE_FALLBACK = (
    "UPSTREAM_ERROR: Actionstep request failed unexpectedly. "
    "Check the request and any write outcome before retrying."
)
AUTH_EXPIRED = (
    "AUTH_FAILED: Actionstep authorization expired. Run actionstep-mcp-setup."
)
ACCESS_DENIED = (
    "PERMISSION_DENIED: Actionstep access denied. "
    "Ask your administrator to check permissions or run actionstep-mcp-setup again."
)


def rate_limit_error(seconds: int, retries: int) -> SafeToolError:
    return SafeToolError(
        f"RATE_LIMITED: Actionstep rate limit reached after {retries} automatic retries. "
        f"Retry in {seconds} seconds."
    )


def transport_error(write: bool) -> SafeToolError:
    if write:
        return SafeToolError(
            "TIMEOUT: Actionstep connection timed out or failed and the write outcome is unknown. "
            "Check whether it completed before retrying."
        )
    return SafeToolError(
        "TIMEOUT: Actionstep connection timed out or failed. Check connectivity and retry."
    )


def safe_error(exc: Exception, *, write: bool = False) -> SafeToolError:
    """Map failures to public messages without forwarding vendor detail or user input."""
    if isinstance(exc, SafeToolError):
        return SafeToolError(str(exc))
    if isinstance(exc, ToolError):
        if isinstance(exc.__cause__, SafeToolError):
            return SafeToolError(str(exc.__cause__))
        return SafeToolError(SAFE_FALLBACK)
    if isinstance(exc, UnsafeURL):
        return SafeToolError(
            "VALIDATION_ERROR: Invalid webhook target_url. "
            "Use public HTTPS and a host approved in ACTIONSTEP_ALLOWED_DESTINATION_HOSTS."
        )
    if isinstance(exc, RequestException):
        return transport_error(write)
    message = str(exc)
    if (
        isinstance(exc, FileNotFoundError) and "ACTIONSTEP" in message
    ) or message.startswith(
        (
            "ACTIONSTEP_API_ENDPOINT not set",
            "No Actionstep OAuth tokens found",
            "ACTIONSTEP_CLIENT_ID and ACTIONSTEP_CLIENT_SECRET are required",
        )
    ):
        return SafeToolError(
            "AUTH_FAILED: Actionstep configuration is incomplete. Run actionstep-mcp-setup."
        )
    if message.startswith(
        ("No refresh token", "Actionstep API error 401", "Token refresh failed (401")
    ):
        return SafeToolError(AUTH_EXPIRED)
    if message.startswith(("Actionstep API error 403", "Token refresh failed (403")):
        return SafeToolError(ACCESS_DENIED)
    if message.startswith("Actionstep API error 404"):
        return SafeToolError(
            "NOT_FOUND: Actionstep record not found. Check the ID with the corresponding list tool."
        )
    if message.startswith("Actionstep API error 429"):
        return SafeToolError(
            "RATE_LIMITED: Actionstep rate limit reached. Wait for the vendor's retry interval."
        )
    if message.startswith(("Actionstep API error 400", "Actionstep API error 422")):
        return SafeToolError(
            "VALIDATION_ERROR: Actionstep rejected the request. Check the supplied values and try again."
        )
    if message.startswith(("Actionstep API error 405", "Actionstep API error 501")):
        return SafeToolError(
            "UNSUPPORTED: Actionstep does not support this request. Use the Actionstep interface."
        )
    if message.startswith("Actionstep API returned a non-JSON response"):
        return SafeToolError(
            "UPSTREAM_ERROR: Actionstep returned an unexpected response. Check the outcome before retrying."
        )
    if isinstance(exc, (ValueError, TypeError)):
        return SafeToolError(
            "VALIDATION_ERROR: Invalid Actionstep request values. Check the input schema and endpoint."
        )
    return SafeToolError(SAFE_FALLBACK)
