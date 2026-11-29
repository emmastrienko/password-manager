"""create rotation tables

Revision ID: 1b44c2589c30
Revises: 294733f4c08d
Create Date: 2026-11-29 15:28:58.787605+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "1b44c2589c30"
down_revision: str | None = "294733f4c08d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "rotation_job",
        sa.Column(
            "trigger",
            sa.Enum(
                "offboarding",
                "bulk_user",
                "bulk_source",
                "single",
                name="trigger",
                native_enum=False,
                create_constraint=True,
                length=24,
            ),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum(
                "running",
                "needs_attention",
                "done",
                name="status",
                native_enum=False,
                create_constraint=True,
                length=24,
            ),
            nullable=False,
        ),
        sa.Column("target_user_id", sa.Uuid(), nullable=True),
        sa.Column("target_source_id", sa.Uuid(), nullable=True),
        sa.Column("initiated_by_id", sa.Uuid(), nullable=True),
        sa.Column("skipped_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), server_default=sa.text("uuidv7()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["initiated_by_id"],
            ["app_user.id"],
            name=op.f("rotation_job_initiated_by_id_fkey"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["target_source_id"],
            ["source.id"],
            name=op.f("rotation_job_target_source_id_fkey"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["target_user_id"],
            ["app_user.id"],
            name=op.f("rotation_job_target_user_id_fkey"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("rotation_job_pkey")),
    )
    op.create_index(
        op.f("rotation_job_created_at_idx"), "rotation_job", ["created_at"], unique=False
    )
    op.create_index(
        op.f("rotation_job_target_user_id_idx"), "rotation_job", ["target_user_id"], unique=False
    )
    op.create_table(
        "rotation_task",
        sa.Column("job_id", sa.Uuid(), nullable=False),
        sa.Column("credential_id", sa.Uuid(), nullable=False),
        sa.Column("pending_secret_id", sa.Uuid(), nullable=True),
        sa.Column("provider", sa.String(length=40), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "manual_required",
                "done",
                "cancelled",
                name="status",
                native_enum=False,
                create_constraint=True,
                length=24,
            ),
            nullable=False,
        ),
        sa.Column("priority", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("completed_by_id", sa.Uuid(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), server_default=sa.text("uuidv7()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["completed_by_id"],
            ["app_user.id"],
            name=op.f("rotation_task_completed_by_id_fkey"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["credential_id"],
            ["credential.id"],
            name=op.f("rotation_task_credential_id_fkey"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["job_id"],
            ["rotation_job.id"],
            name=op.f("rotation_task_job_id_fkey"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["pending_secret_id"],
            ["credential_secret.id"],
            name=op.f("rotation_task_pending_secret_id_fkey"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("rotation_task_pkey")),
    )
    op.create_index(
        op.f("rotation_task_credential_id_idx"), "rotation_task", ["credential_id"], unique=False
    )
    op.create_index(op.f("rotation_task_job_id_idx"), "rotation_task", ["job_id"], unique=False)
    op.create_index(
        "rotation_task_one_open_key",
        "rotation_task",
        ["credential_id"],
        unique=True,
        postgresql_where=sa.text("status = 'manual_required'"),
    )
    op.create_index(op.f("rotation_task_status_idx"), "rotation_task", ["status"], unique=False)
    op.add_column(
        "source",
        sa.Column(
            "rotation_provider", sa.String(length=40), server_default="manual", nullable=False
        ),
    )


def downgrade() -> None:
    op.drop_column("source", "rotation_provider")
    op.drop_index(op.f("rotation_task_status_idx"), table_name="rotation_task")
    op.drop_index(
        "rotation_task_one_open_key",
        table_name="rotation_task",
        postgresql_where=sa.text("status = 'manual_required'"),
    )
    op.drop_index(op.f("rotation_task_job_id_idx"), table_name="rotation_task")
    op.drop_index(op.f("rotation_task_credential_id_idx"), table_name="rotation_task")
    op.drop_table("rotation_task")
    op.drop_index(op.f("rotation_job_target_user_id_idx"), table_name="rotation_job")
    op.drop_index(op.f("rotation_job_created_at_idx"), table_name="rotation_job")
    op.drop_table("rotation_job")
