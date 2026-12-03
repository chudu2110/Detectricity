"""Keep the unidentified appliance remainder outside named rooms."""

from alembic import op

revision = "6d9b4f2a1c80"
down_revision = "7a3d91e4c2b0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE public.tb_device
        SET name = 'Other', room = NULL
        WHERE origin = 'nilm' AND device_type_code = 'other'
          AND deleted_at IS NULL
        """
    )


def downgrade() -> None:
    # The prior room and label were arbitrary and cannot be reconstructed.
    pass
