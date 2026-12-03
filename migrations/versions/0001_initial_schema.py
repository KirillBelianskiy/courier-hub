"""Declare the initial database revision for the courier service."""

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: tuple[str, ...] | None = None
depends_on: tuple[str, ...] | None = None


def upgrade() -> None:
    """Create the baseline schema without address archiving, then grant required access."""
    raise NotImplementedError


def downgrade() -> None:
    """Drop baseline objects in dependency order and retain the provisioned schema."""
    raise NotImplementedError
