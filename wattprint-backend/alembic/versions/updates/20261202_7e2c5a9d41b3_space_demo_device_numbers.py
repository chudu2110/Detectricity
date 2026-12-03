"""Put a space before demo appliance numbers and keep Other unassigned."""

from alembic import op

revision = "7e2c5a9d41b3"
down_revision = "6d9b4f2a1c80"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        r"""
        UPDATE public.tb_device
        SET name = regexp_replace(name, '([[:alpha:]])([0-9]+)$', '\1 \2')
        WHERE origin = 'nilm' AND device_type_code <> 'other'
          AND deleted_at IS NULL
          AND name ~ '([[:alpha:]])([0-9]+)$'
        """
    )
    op.execute(
        """
        UPDATE public.tb_device
        SET name = 'Other', room = NULL
        WHERE origin = 'nilm' AND device_type_code = 'other'
          AND deleted_at IS NULL
        """
    )


def downgrade() -> None:
    # Existing user-chosen names cannot be distinguished from defaults.
    pass
