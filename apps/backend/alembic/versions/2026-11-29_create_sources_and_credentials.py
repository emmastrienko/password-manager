"""create sources and credentials

Revision ID: 34bd226c7529
Revises: 9111707bda5d
Create Date: 2026-11-29 14:28:22.200924+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "34bd226c7529"
down_revision: str | None = "9111707bda5d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "source",
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("url", sa.String(length=500), nullable=True),
        sa.Column("logo_path", sa.String(length=255), nullable=True),
        sa.Column("password_policy", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("id", sa.Uuid(), server_default=sa.text("uuidv7()"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("source_pkey")),
    )
    op.create_index(
        "source_name_key",
        "source",
        [sa.literal_column("lower(name)")],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_table(
        "credential",
        sa.Column("source_id", sa.Uuid(), nullable=False),
        sa.Column("login", sa.String(length=255), nullable=False),
        sa.Column("comment_enc", sa.LargeBinary(), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "active",
                "rotation_pending",
                name="status",
                native_enum=False,
                create_constraint=True,
                length=24,
            ),
            nullable=False,
        ),
        sa.Column(
            "password_changed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("uuidv7()"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["source.id"],
            name=op.f("credential_source_id_fkey"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("credential_pkey")),
    )
    op.create_index(op.f("credential_source_id_idx"), "credential", ["source_id"], unique=False)
    op.create_index(
        "credential_source_id_login_key",
        "credential",
        ["source_id", sa.literal_column("lower(login)")],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_table(
        "credential_secret",
        sa.Column("credential_id", sa.Uuid(), nullable=False),
        sa.Column("ciphertext", sa.LargeBinary(), nullable=False),
        sa.Column(
            "state",
            sa.Enum(
                "pending",
                "active",
                "retired",
                name="state",
                native_enum=False,
                create_constraint=True,
                length=16,
            ),
            nullable=False,
        ),
        sa.Column("created_by_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("activated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("retired_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), server_default=sa.text("uuidv7()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["app_user.id"],
            name=op.f("credential_secret_created_by_id_fkey"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["credential_id"],
            ["credential.id"],
            name=op.f("credential_secret_credential_id_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("credential_secret_pkey")),
    )
    op.create_index(
        op.f("credential_secret_credential_id_idx"),
        "credential_secret",
        ["credential_id"],
        unique=False,
    )
    op.create_index(
        "credential_secret_one_active_key",
        "credential_secret",
        ["credential_id"],
        unique=True,
        postgresql_where=sa.text("state = 'active'"),
    )
    op.create_index(
        "credential_secret_one_pending_key",
        "credential_secret",
        ["credential_id"],
        unique=True,
        postgresql_where=sa.text("state = 'pending'"),
    )


def downgrade() -> None:
    op.drop_index(
        "credential_secret_one_pending_key",
        table_name="credential_secret",
        postgresql_where=sa.text("state = 'pending'"),
    )
    op.drop_index(
        "credential_secret_one_active_key",
        table_name="credential_secret",
        postgresql_where=sa.text("state = 'active'"),
    )
    op.drop_index(op.f("credential_secret_credential_id_idx"), table_name="credential_secret")
    op.drop_table("credential_secret")
    op.drop_index(
        "credential_source_id_login_key",
        table_name="credential",
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.drop_index(op.f("credential_source_id_idx"), table_name="credential")
    op.drop_table("credential")
    op.drop_index(
        "source_name_key", table_name="source", postgresql_where=sa.text("deleted_at IS NULL")
    )
    op.drop_table("source")
