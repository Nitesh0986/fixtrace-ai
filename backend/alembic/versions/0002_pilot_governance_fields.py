"""Add field pilot data quality, provenance, and speed confounder columns

Revision ID: 0002_pilot_governance
Revises: 0001_initial
Create Date: 2026-12-15

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0002_pilot_governance"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("evidence_files") as batch_op:
        batch_op.add_column(sa.Column("evidence_source", sa.String(64), nullable=False, server_default="field_camera"))
        batch_op.add_column(sa.Column("captured_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("exif_gps_latitude", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("exif_gps_longitude", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("exif_gps_present", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(
            sa.Column(
                "gps_trust_note",
                sa.String(255),
                nullable=False,
                server_default="EXIF/device GPS is self-reported and NOT verified as tamper-proof; EXIF stripped from saved file.",
            )
        )
        batch_op.add_column(sa.Column("reported_latitude", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("reported_longitude", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("image_quality_status", sa.String(32), nullable=False, server_default="unassessed"))
        batch_op.add_column(sa.Column("weather_condition", sa.String(64), nullable=True))
        batch_op.add_column(sa.Column("lighting_condition", sa.String(64), nullable=True))

    with op.batch_alter_table("inspections") as batch_op:
        batch_op.add_column(sa.Column("weather_condition", sa.String(64), nullable=True))
        batch_op.add_column(sa.Column("lighting_condition", sa.String(64), nullable=True))
        batch_op.add_column(sa.Column("road_condition", sa.String(64), nullable=True))
        batch_op.add_column(sa.Column("image_quality", sa.String(64), nullable=True))
        batch_op.add_column(sa.Column("evidence_provenance", sa.String(64), nullable=True))
        batch_op.add_column(sa.Column("traffic_volume_vpd", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("pedestrian_activity", sa.String(32), nullable=True))
        batch_op.add_column(sa.Column("gps_accuracy_m", sa.Float(), nullable=True))

    with op.batch_alter_table("effectiveness_measurements") as batch_op:
        batch_op.add_column(sa.Column("median_speed_kmh", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("vehicle_count", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("speed_distribution", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("time_of_day_window", sa.String(100), nullable=True))
        batch_op.add_column(sa.Column("traffic_volume_vph", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("heavy_vehicle_pct", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("weather_condition", sa.String(64), nullable=True))
        batch_op.add_column(sa.Column("road_geometry_notes", sa.String(255), nullable=True))
        batch_op.add_column(sa.Column("enforcement_present", sa.String(32), nullable=True))
        batch_op.add_column(sa.Column("season_label", sa.String(64), nullable=True))
        batch_op.add_column(sa.Column("study_design", sa.String(64), nullable=True, server_default="simple_before_after"))
        batch_op.add_column(sa.Column("control_site_name", sa.String(160), nullable=True))
        batch_op.add_column(sa.Column("control_avg_speed_kmh", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("control_p85_speed_kmh", sa.Float(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("effectiveness_measurements") as batch_op:
        for col in [
            "control_p85_speed_kmh", "control_avg_speed_kmh", "control_site_name", "study_design",
            "season_label", "enforcement_present", "road_geometry_notes", "weather_condition",
            "heavy_vehicle_pct", "traffic_volume_vph", "time_of_day_window", "speed_distribution",
            "vehicle_count", "median_speed_kmh",
        ]:
            batch_op.drop_column(col)

    with op.batch_alter_table("inspections") as batch_op:
        for col in [
            "gps_accuracy_m", "pedestrian_activity", "traffic_volume_vpd", "evidence_provenance",
            "image_quality", "road_condition", "lighting_condition", "weather_condition",
        ]:
            batch_op.drop_column(col)

    with op.batch_alter_table("evidence_files") as batch_op:
        for col in [
            "lighting_condition", "weather_condition", "image_quality_status", "reported_longitude",
            "reported_latitude", "gps_trust_note", "exif_gps_present", "exif_gps_longitude",
            "exif_gps_latitude", "captured_at", "evidence_source",
        ]:
            batch_op.drop_column(col)
