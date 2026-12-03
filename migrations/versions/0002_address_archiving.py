"""Declare the data-preserving address archiving revision."""

revision: str = "0002_address_archiving"
down_revision: str | None = "0001_initial_schema"
branch_labels: tuple[str, ...] | None = None
depends_on: tuple[str, ...] | None = None


def upgrade() -> None:
    """Add the nullable archive timestamp, its check and a partial address book index."""
    raise NotImplementedError


def downgrade() -> None:
    """Revert the archive column after explicitly resolving archived records."""
    raise NotImplementedError
