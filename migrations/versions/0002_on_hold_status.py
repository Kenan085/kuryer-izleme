"""Yeni status: on_hold (gözləmədə).

Revision ID: 0002
Revises: 0001
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

OLD = "('created', 'assigned', 'picked_up', 'in_transit', 'delivered', 'failed', 'returned', 'cancelled')"  # noqa: E501
NEW = "('created', 'assigned', 'picked_up', 'in_transit', 'on_hold', 'delivered', 'failed', 'returned', 'cancelled')"  # noqa: E501


def upgrade() -> None:
    op.drop_constraint("orders_status_valid", "orders", type_="check")
    op.create_check_constraint("orders_status_valid", "orders", f"status IN {NEW}")


def downgrade() -> None:
    op.drop_constraint("orders_status_valid", "orders", type_="check")
    op.create_check_constraint("orders_status_valid", "orders", f"status IN {OLD}")
