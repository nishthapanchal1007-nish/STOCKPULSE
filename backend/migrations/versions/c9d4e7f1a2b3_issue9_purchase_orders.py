"""issue9_purchase_orders

Revision ID: c9d4e7f1a2b3
Revises: 8b3c1d2e4f5a
Create Date: 2026-12-20 01:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c9d4e7f1a2b3"
down_revision: Union[str, None] = "8b3c1d2e4f5a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if "purchase_orders" not in insp.get_table_names():
        op.create_table(
            "purchase_orders",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("po_code", sa.String(length=32), nullable=False),
            sa.Column("distributor_id", sa.Integer(), nullable=False),
            sa.Column("warehouse_id", sa.Integer(), nullable=False),
            sa.Column("product_id", sa.Integer(), nullable=False),
            sa.Column("sku", sa.String(length=64), nullable=False),
            sa.Column("product_name", sa.String(length=180), nullable=False),
            sa.Column("quantity", sa.Integer(), nullable=False),
            sa.Column("unit_cost", sa.Float(), nullable=False),
            sa.Column("total_cost", sa.Float(), nullable=False),
            sa.Column("supplier_name", sa.String(length=160), nullable=True),
            sa.Column("supplier_reference", sa.String(length=100), nullable=True),
            sa.Column("notes", sa.String(length=400), nullable=True),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="draft"),
            sa.Column("created_by_user_id", sa.Integer(), nullable=True),
            sa.Column("approved_by_user_id", sa.Integer(), nullable=True),
            sa.Column("received_by_user_id", sa.Integer(), nullable=True),
            sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("received_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("quantity > 0", name="ck_po_qty_positive"),
            sa.CheckConstraint("unit_cost >= 0", name="ck_po_unit_cost_nonneg"),
            sa.ForeignKeyConstraint(["approved_by_user_id"], ["users.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["distributor_id"], ["distributors.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["received_by_user_id"], ["users.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["warehouse_id"], ["warehouses.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_purchase_orders_id", "purchase_orders", ["id"], unique=False)
        op.create_index("ix_purchase_orders_po_code", "purchase_orders", ["po_code"], unique=True)
        op.create_index("ix_purchase_orders_distributor_id", "purchase_orders", ["distributor_id"], unique=False)
        op.create_index("ix_purchase_orders_warehouse_id", "purchase_orders", ["warehouse_id"], unique=False)
        op.create_index("ix_purchase_orders_product_id", "purchase_orders", ["product_id"], unique=False)
        op.create_index("ix_purchase_orders_sku", "purchase_orders", ["sku"], unique=False)
        op.create_index("ix_purchase_orders_status", "purchase_orders", ["status"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if "purchase_orders" in insp.get_table_names():
        op.drop_table("purchase_orders")
