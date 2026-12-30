"""Add immutable catalogue snapshots to orders.

This repository previously relied on SQLAlchemy create_all at startup and did
not ship a versioned Alembic baseline. Create any missing application tables
first, then safely add/backfill snapshot columns on existing installations.
"""
from alembic import op
import sqlalchemy as sa

from bot.db.base import Base
from bot.db import models  # noqa: F401 - register all models

revision = "20261230_0002"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    # Supports fresh databases as well as installations created by init_db().
    Base.metadata.create_all(bind=bind, checkfirst=True)

    # Existing installations already have the legacy order_status enum.
    # Add the independent order/fulfilment lifecycle values without removing
    # legacy values needed to read historical rows.
    for status_value in (
        "order_recorded",
        "awaiting_confirmation",
        "ready_for_admin_handling",
        "in_progress",
        "completed",
    ):
        op.execute(sa.text(
            f"ALTER TYPE order_status ADD VALUE IF NOT EXISTS '{status_value}'"
        ))


    inspector = sa.inspect(bind)
    existing = {column["name"] for column in inspector.get_columns("orders")}
    additions = [
        sa.Column("submission_key", sa.String(length=64), nullable=True),
        sa.Column("service_code_snapshot", sa.String(length=50), nullable=True),
        sa.Column("service_name_snapshot", sa.String(length=255), nullable=True),
        sa.Column("package_code_snapshot", sa.String(length=50), nullable=True),
        sa.Column("package_name_snapshot", sa.String(length=255), nullable=True),
        sa.Column("package_inclusions_snapshot", sa.Text(), nullable=True),
        sa.Column("package_duration_snapshot", sa.String(length=100), nullable=True),
    ]
    for column in additions:
        if column.name not in existing:
            op.add_column("orders", column)

    indexes = {index["name"] for index in sa.inspect(bind).get_indexes("orders")}
    if "ix_orders_submission_key" not in indexes:
        op.create_index(
            "ix_orders_submission_key",
            "orders",
            ["submission_key"],
            unique=True,
        )

    # Preserve the catalogue values currently associated with existing orders.
    op.execute(sa.text("""
        UPDATE orders AS o
        SET service_code_snapshot = s.code,
            service_name_snapshot = s.name,
            package_code_snapshot = p.code,
            package_name_snapshot = p.name,
            package_inclusions_snapshot = p.inclusions,
            package_duration_snapshot = p.duration_or_qty
        FROM packages AS p
        JOIN services AS s ON s.id = p.service_id
        WHERE o.package_id = p.id
          AND (
            o.service_code_snapshot IS NULL
            OR o.service_name_snapshot IS NULL
            OR o.package_code_snapshot IS NULL
            OR o.package_name_snapshot IS NULL
          )
    """))

    # Legacy rows are backfilled above. Keep the core identifying snapshots required.
    op.alter_column("orders", "service_code_snapshot", existing_type=sa.String(50), nullable=False)
    op.alter_column("orders", "service_name_snapshot", existing_type=sa.String(255), nullable=False)
    op.alter_column("orders", "package_code_snapshot", existing_type=sa.String(50), nullable=False)
    op.alter_column("orders", "package_name_snapshot", existing_type=sa.String(255), nullable=False)


def downgrade() -> None:
    bind = op.get_bind()
    existing = {column["name"] for column in sa.inspect(bind).get_columns("orders")}
    indexes = {index["name"] for index in sa.inspect(bind).get_indexes("orders")}
    if "ix_orders_submission_key" in indexes:
        op.drop_index("ix_orders_submission_key", table_name="orders")
    for name in (
        "submission_key",
        "package_duration_snapshot",
        "package_inclusions_snapshot",
        "package_name_snapshot",
        "package_code_snapshot",
        "service_name_snapshot",
        "service_code_snapshot",
    ):
        if name in existing:
            op.drop_column("orders", name)
