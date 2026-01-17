"""Add openai_tool_call_id column to tool_calls table.

Revision ID: 002
Revises: 001
Create Date: 2026-01-16 00:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add openai_tool_call_id column to store OpenAI-style tool call IDs
    op.add_column(
        "tool_calls",
        sa.Column("openai_tool_call_id", sa.String(255), nullable=True),
    )
    op.create_index(
        "ix_tool_calls_openai_tool_call_id",
        "tool_calls",
        ["openai_tool_call_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_tool_calls_openai_tool_call_id", table_name="tool_calls")
    op.drop_column("tool_calls", "openai_tool_call_id")
