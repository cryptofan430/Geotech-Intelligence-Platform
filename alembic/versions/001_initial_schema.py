"""Initial schema

Revision ID: 001
Revises:
Create Date: 2026-05-29
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geometry

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    op.create_table(
        "projects",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("client", sa.String(length=255), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "boreholes",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=True),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("location", Geometry(geometry_type="POINT", srid=4326), nullable=True),
        sa.Column("elevation_m", sa.Float(), nullable=True),
        sa.Column("groundwater_depth_m", sa.Float(), nullable=True),
        sa.Column("total_depth_m", sa.Float(), nullable=True),
        sa.Column("coordinate_system", sa.String(length=64), nullable=True),
        sa.Column("raw_location", sa.String(length=255), nullable=True),
        sa.Column("source_filename", sa.String(length=512), nullable=True),
        sa.Column("extraction_confidence", sa.Float(), nullable=True),
        sa.Column("raw_extraction", sa.dialects.postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_boreholes_code", "boreholes", ["code"])

    op.create_table(
        "soil_layers",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("borehole_id", sa.UUID(), nullable=False),
        sa.Column("depth_from_m", sa.Float(), nullable=False),
        sa.Column("depth_to_m", sa.Float(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("uscs_class", sa.String(length=16), nullable=True),
        sa.Column("color", sa.String(length=64), nullable=True),
        sa.Column("consistency", sa.String(length=64), nullable=True),
        sa.ForeignKeyConstraint(["borehole_id"], ["boreholes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "spt_readings",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("borehole_id", sa.UUID(), nullable=False),
        sa.Column("depth_m", sa.Float(), nullable=False),
        sa.Column("n_value", sa.Integer(), nullable=True),
        sa.Column("blows_1", sa.Integer(), nullable=True),
        sa.Column("blows_2", sa.Integer(), nullable=True),
        sa.Column("blows_3", sa.Integer(), nullable=True),
        sa.Column("recovery_pct", sa.Float(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["borehole_id"], ["boreholes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "ingest_jobs",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("filename", sa.String(length=512), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("borehole_id", sa.UUID(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["borehole_id"], ["boreholes.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("ingest_jobs")
    op.drop_table("spt_readings")
    op.drop_table("soil_layers")
    op.drop_index("ix_boreholes_code", table_name="boreholes")
    op.drop_table("boreholes")
    op.drop_table("projects")
