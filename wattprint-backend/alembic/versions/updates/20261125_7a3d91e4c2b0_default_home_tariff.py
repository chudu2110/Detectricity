"""Give new homes the Vietnamese residential tariff for bill estimates."""

import sqlalchemy as sa
from alembic import op

revision = "7a3d91e4c2b0"
down_revision = "649262187856"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().execute(sa.text("""
        UPDATE public.tb_home SET tariff_plan_code = 'vn_residential'
        WHERE tariff_plan_code IS NULL
    """))


def downgrade() -> None:
    # Keep tariff choices made after the migration.
    pass
