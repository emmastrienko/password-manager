"""create clients and access

Revision ID: 294733f4c08d
Revises: 34bd226c7529
Create Date: 2026-11-29 15:02:15.799514+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "294733f4c08d"
down_revision: str | None = "34bd226c7529"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "client",
        sa.Column("full_name", sa.String(length=200), nullable=False),
        sa.Column("phone", sa.String(length=32), nullable=True),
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
        sa.PrimaryKeyConstraint("id", name=op.f("client_pkey")),
    )
    op.create_table(
        "client_access",
        sa.Column("client_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("granted_by_id", sa.Uuid(), nullable=True),
        sa.Column(
            "granted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_by_id", sa.Uuid(), nullable=True),
        sa.Column("id", sa.Uuid(), server_default=sa.text("uuidv7()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["client_id"],
            ["client.id"],
            name=op.f("client_access_client_id_fkey"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["granted_by_id"],
            ["app_user.id"],
            name=op.f("client_access_granted_by_id_fkey"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["revoked_by_id"],
            ["app_user.id"],
            name=op.f("client_access_revoked_by_id_fkey"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["app_user.id"],
            name=op.f("client_access_user_id_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("client_access_pkey")),
    )
    op.create_index(
        "client_access_active_key",
        "client_access",
        ["user_id", "client_id"],
        unique=True,
        postgresql_where=sa.text("revoked_at IS NULL"),
    )
    op.create_index(
        op.f("client_access_client_id_idx"), "client_access", ["client_id"], unique=False
    )
    op.create_index(op.f("client_access_user_id_idx"), "client_access", ["user_id"], unique=False)
    op.create_table(
        "credential_access",
        sa.Column("credential_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("granted_by_id", sa.Uuid(), nullable=True),
        sa.Column(
            "granted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_by_id", sa.Uuid(), nullable=True),
        sa.Column("id", sa.Uuid(), server_default=sa.text("uuidv7()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["credential_id"],
            ["credential.id"],
            name=op.f("credential_access_credential_id_fkey"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["granted_by_id"],
            ["app_user.id"],
            name=op.f("credential_access_granted_by_id_fkey"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["revoked_by_id"],
            ["app_user.id"],
            name=op.f("credential_access_revoked_by_id_fkey"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["app_user.id"],
            name=op.f("credential_access_user_id_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("credential_access_pkey")),
    )
    op.create_index(
        "credential_access_active_key",
        "credential_access",
        ["user_id", "credential_id"],
        unique=True,
        postgresql_where=sa.text("revoked_at IS NULL"),
    )
    op.create_index(
        op.f("credential_access_credential_id_idx"),
        "credential_access",
        ["credential_id"],
        unique=False,
    )
    op.create_index(
        op.f("credential_access_user_id_idx"), "credential_access", ["user_id"], unique=False
    )
    op.add_column("credential", sa.Column("client_id", sa.Uuid(), nullable=True))
    op.create_index(op.f("credential_client_id_idx"), "credential", ["client_id"], unique=False)
    op.create_foreign_key(
        op.f("credential_client_id_fkey"),
        "credential",
        "client",
        ["client_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("credential_client_id_fkey"), "credential", type_="foreignkey")
    op.drop_index(op.f("credential_client_id_idx"), table_name="credential")
    op.drop_column("credential", "client_id")
    op.drop_index(op.f("credential_access_user_id_idx"), table_name="credential_access")
    op.drop_index(op.f("credential_access_credential_id_idx"), table_name="credential_access")
    op.drop_index(
        "credential_access_active_key",
        table_name="credential_access",
        postgresql_where=sa.text("revoked_at IS NULL"),
    )
    op.drop_table("credential_access")
    op.drop_index(op.f("client_access_user_id_idx"), table_name="client_access")
    op.drop_index(op.f("client_access_client_id_idx"), table_name="client_access")
    op.drop_index(
        "client_access_active_key",
        table_name="client_access",
        postgresql_where=sa.text("revoked_at IS NULL"),
    )
    op.drop_table("client_access")
    op.drop_table("client")
