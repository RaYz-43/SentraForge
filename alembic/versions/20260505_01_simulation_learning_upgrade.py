"""simulation learning upgrade

Revision ID: 20260505_01
Revises: 20260504_01
Create Date: 2026-05-05 09:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260505_01"
down_revision = "20260504_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "simulation_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("session_id", sa.String(length=100), nullable=False),
        sa.Column("scenario", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="running"),
        sa.Column("review", sa.Text(), nullable=False, server_default=""),
        sa.Column("next_steps", sa.Text(), nullable=False, server_default=""),
        sa.Column("rounds_completed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_simulation_sessions_session_id", "simulation_sessions", ["session_id"], unique=True)

    op.create_table(
        "simulation_rounds",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("session_id", sa.String(length=100), nullable=False),
        sa.Column("round_number", sa.Integer(), nullable=False),
        sa.Column("phase", sa.String(length=50), nullable=False),
        sa.Column("event_id", sa.String(length=100), nullable=False),
        sa.Column("detected", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("analysis", sa.Text(), nullable=False),
        sa.Column("response_action", sa.Text(), nullable=False),
        sa.Column("response_mode", sa.String(length=50), nullable=False),
        sa.Column("policy_reason", sa.Text(), nullable=False),
        sa.Column("approval_id", sa.String(length=100), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="completed"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_simulation_rounds_session_id", "simulation_rounds", ["session_id"], unique=False)
    op.create_index("ix_simulation_rounds_event_id", "simulation_rounds", ["event_id"], unique=True)

    op.add_column("incident_memory", sa.Column("session_id", sa.String(length=100), nullable=True))
    op.add_column("incident_memory", sa.Column("round_number", sa.Integer(), nullable=True))
    op.add_column("incident_memory", sa.Column("category", sa.String(length=100), nullable=True))
    op.add_column("incident_memory", sa.Column("outcome", sa.String(length=50), nullable=True))
    op.add_column("incident_memory", sa.Column("bias_score", sa.Float(), nullable=True, server_default="0"))
    op.create_index("ix_incident_memory_session_id", "incident_memory", ["session_id"], unique=False)
    op.create_index("ix_incident_memory_category", "incident_memory", ["category"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_incident_memory_category", table_name="incident_memory")
    op.drop_index("ix_incident_memory_session_id", table_name="incident_memory")
    op.drop_column("incident_memory", "bias_score")
    op.drop_column("incident_memory", "outcome")
    op.drop_column("incident_memory", "category")
    op.drop_column("incident_memory", "round_number")
    op.drop_column("incident_memory", "session_id")

    op.drop_index("ix_simulation_rounds_event_id", table_name="simulation_rounds")
    op.drop_index("ix_simulation_rounds_session_id", table_name="simulation_rounds")
    op.drop_table("simulation_rounds")

    op.drop_index("ix_simulation_sessions_session_id", table_name="simulation_sessions")
    op.drop_table("simulation_sessions")
