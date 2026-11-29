from enum import StrEnum


class RotationTrigger(StrEnum):
    OFFBOARDING = "offboarding"
    BULK_USER = "bulk_user"
    BULK_SOURCE = "bulk_source"
    SINGLE = "single"


class JobStatus(StrEnum):
    # Reserved for the background worker that API providers will need; v1 rotates inline.
    RUNNING = "running"
    NEEDS_ATTENTION = "needs_attention"
    DONE = "done"


class TaskStatus(StrEnum):
    MANUAL_REQUIRED = "manual_required"
    DONE = "done"
    CANCELLED = "cancelled"


DEFAULT_PROVIDER = "manual"
