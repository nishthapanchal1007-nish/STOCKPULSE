"""issue5_capacity_and_stock_bounds

Revision ID: 8b3c1d2e4f5a
Revises: 5e5a6c867e90
Create Date: 2026-12-19 18:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "8b3c1d2e4f5a"
down_revision: Union[str, None] = "5e5a6c867e90"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    wh_cols = {c["name"] for c in insp.get_columns("warehouses")}
    if "capacity_units" not in wh_cols:
        with op.batch_alter_table("warehouses", schema=None) as batch_op:
            batch_op.add_column(
                sa.Column("capacity_units", sa.Integer(), nullable=False, server_default="5000")
            )

    # Normalize any legacy out-of-range rows before adding CHECK constraints
    op.execute(sa.text("UPDATE warehouses SET capacity_units = 5000 WHERE capacity_units IS NULL OR capacity_units <= 0"))
    op.execute(sa.text("UPDATE inventory SET max_stock_level = min_stock_level WHERE max_stock_level < min_stock_level"))

    wh_checks = {ck.get("name") for ck in insp.get_check_constraints("warehouses")}
    if "ck_warehouse_capacity_positive" not in wh_checks:
        with op.batch_alter_table("warehouses", schema=None) as batch_op:
            batch_op.create_check_constraint("ck_warehouse_capacity_positive", "capacity_units > 0")

    inv_checks = {ck.get("name") for ck in insp.get_check_constraints("inventory")}
    if "ck_inv_min_le_max" not in inv_checks:
        with op.batch_alter_table("inventory", schema=None) as batch_op:
            batch_op.create_check_constraint("ck_inv_min_le_max", "min_stock_level <= max_stock_level")


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    inv_checks = {ck.get("name") for ck in insp.get_check_constraints("inventory")}
    if "ck_inv_min_le_max" in inv_checks:
        with op.batch_alter_table("inventory", schema=None) as batch_op:
            batch_op.drop_constraint("ck_inv_min_le_max", type_="check")

    wh_checks = {ck.get("name") for ck in insp.get_check_constraints("warehouses")}
    if "ck_warehouse_capacity_positive" in wh_checks:
        with op.batch_alter_table("warehouses", schema=None) as batch_op:
            batch_op.drop_constraint("ck_warehouse_capacity_positive", type_="check")
