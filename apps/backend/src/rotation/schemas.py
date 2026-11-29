import uuid
from datetime import datetime
from typing import Annotated

from pydantic import StringConstraints

from src.credentials.constants import RevealPurpose
from src.credentials.schemas import CredentialRead
from src.pagination import Page
from src.rotation.constants import JobStatus, RotationTrigger, TaskStatus
from src.schemas import CustomModel
from src.sources.schemas import SourceRef
from src.users.schemas import UserRef


class JobProgress(CustomModel):
    total: int
    done: int
    manual_required: int
    cancelled: int


class RotationJobRead(CustomModel):
    id: uuid.UUID
    trigger: RotationTrigger
    status: JobStatus
    target_user: UserRef | None
    target_source: SourceRef | None
    initiated_by: UserRef | None
    skipped_count: int
    created_at: datetime
    finished_at: datetime | None
    progress: JobProgress


class TaskExposure(CustomModel):
    """When the person the job is about last saw this password: "Скопіював 5 днів тому"."""

    purpose: RevealPurpose
    at: datetime


class RotationTaskRead(CustomModel):
    id: uuid.UUID
    job_id: uuid.UUID
    credential: CredentialRead
    provider: str
    status: TaskStatus
    priority: bool
    note: str | None
    created_at: datetime
    completed_by: UserRef | None
    completed_at: datetime | None
    # Only for jobs about a person (offboarding, their passwords): their last reveal.
    exposure: TaskExposure | None = None


class RotationJobDetail(RotationJobRead):
    tasks: list[RotationTaskRead]


class JobFilters(CustomModel):
    trigger: RotationTrigger | None = None
    status: JobStatus | None = None


class TaskFilters(CustomModel):
    status: TaskStatus | None = TaskStatus.MANUAL_REQUIRED
    q: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = None


class TaskPage(Page[RotationTaskRead]):
    # Open tasks, whatever the filters: the badge in the navigation.
    open_total: int


class TaskCancel(CustomModel):
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None


class PendingPassword(CustomModel):
    password: str
