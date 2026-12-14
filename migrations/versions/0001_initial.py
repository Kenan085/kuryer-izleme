"""İlkin sxem: couriers, orders, status_events.

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

STATUSES = "('created', 'assigned', 'picked_up', 'in_transit', 'delivered', 'failed', 'returned', 'cancelled')"  # noqa: E501


def upgrade() -> None:
    op.create_table(
        "couriers",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("full_name", sa.String(100), nullable=False),
        sa.Column("phone", sa.String(20), nullable=False, unique=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
    )

    op.create_table(
        "orders",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("tracking_code", sa.String(20), nullable=False, unique=True),
        sa.Column("sender_name", sa.String(100), nullable=False),
        sa.Column("recipient_name", sa.String(100), nullable=False),
        sa.Column("recipient_phone", sa.String(20), nullable=False),
        sa.Column("address", sa.String(300), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="created"),
        sa.Column("courier_id", sa.Integer, sa.ForeignKey("couriers.id"), nullable=True),
        sa.Column("failed_attempts", sa.Integer, nullable=False, server_default="0"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint(f"status IN {STATUSES}", name="orders_status_valid"),
        sa.CheckConstraint("failed_attempts >= 0", name="orders_failed_attempts_non_negative"),
        # Kuryer təyin olunmamış sifariş yalnız 'created' və ya 'cancelled' ola bilər
        sa.CheckConstraint(
            "courier_id IS NOT NULL OR status IN ('created', 'cancelled')",
            name="orders_courier_required",
        ),
    )
    op.create_index("ix_orders_courier_status", "orders", ["courier_id", "status"])

    op.create_table(
        "status_events",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("order_id", sa.Integer, sa.ForeignKey("orders.id"), nullable=False),
        sa.Column("from_status", sa.String(20), nullable=False),
        sa.Column("to_status", sa.String(20), nullable=False),
        sa.Column("actor", sa.String(20), nullable=False),
        sa.Column("courier_id", sa.Integer, sa.ForeignKey("couriers.id"), nullable=True),
        sa.Column("note", sa.String(200), nullable=False, server_default=""),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint("actor IN ('dispatcher', 'courier')", name="status_events_actor_valid"),
    )
    op.create_index("ix_status_events_order_id", "status_events", ["order_id"])


def downgrade() -> None:
    op.drop_table("status_events")
    op.drop_table("orders")
    op.drop_table("couriers")
