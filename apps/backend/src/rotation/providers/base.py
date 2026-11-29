"""The extension point for changing passwords on real sites.

v1 ships `manual` (a person changes the password and confirms) and `fake` (for tests).
A real adapter (Google Workspace, Microsoft 365…) implements `RotationProvider`, is added
to the registry, and is selected per source with `source.rotation_provider`; the rotation
core does not change. See docs/ROTATION_PROVIDERS.md.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol


class Capability(StrEnum):
    SET_PASSWORD = "set_password"
    REVOKE_SESSIONS = "revoke_sessions"
    SUSPEND_ACCOUNT = "suspend_account"
    REMOVE_MEMBER = "remove_member"


class RotationOutcome(StrEnum):
    DONE = "done"  # the site already uses the new password
    MANUAL_REQUIRED = "manual_required"  # a person has to change it and confirm
    RETRYABLE_ERROR = "retryable_error"
    FATAL_ERROR = "fatal_error"


@dataclass(frozen=True, slots=True)
class RotationContext:
    login: str
    new_password: str
    source_url: str | None
    # Decrypted provider settings (e.g. a service account), when providers need them.
    config: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class RotationResult:
    outcome: RotationOutcome
    note: str | None = None


class RotationProvider(Protocol):
    key: str
    capabilities: frozenset[Capability]

    async def rotate(self, ctx: RotationContext) -> RotationResult: ...
