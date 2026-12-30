"""Move legacy payment-derived order states into the independent payment field.

Revision ID: 20261230_0003
Revises: 20261230_0002
"""
from alembic import op
import sqlalchemy as sa

revision = "20261230_0003"
down_revision = "20261230_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Payment state is already preserved in orders.payment_status. Normalise
    # the old overloaded order.status values to the new fulfilment lifecycle.
    op.execute(sa.text("""
        UPDATE orders
        SET status = 'order_recorded'
        WHERE status::text IN (
            'awaiting_payment',
            'payment_under_review',
            'payment_confirmed'
        )
    """))


def downgrade() -> None:
    # The original order status did not reliably encode a distinct lifecycle
    # once payment_status became authoritative, so this data migration is
    # intentionally irreversible.
    pass
