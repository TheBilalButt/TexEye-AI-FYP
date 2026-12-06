"""Phase 1 initial schema (SRDS Table 5.7 subset + technical auth_session).

Revision ID: 0001_phase1_initial
Revises:
Create Date: 2026-12-06
"""
import sqlalchemy as sa
from alembic import op

revision = "0001_phase1_initial"
down_revision = None
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)
ACTIVE = sa.text("status IN ('Ready', 'Running')")
SEV = "('Minor','Major','Critical')"


def upgrade() -> None:
    op.create_table(
        "role",
        sa.Column("role_id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(50), nullable=False),
        sa.UniqueConstraint("name", name="uq_role_name"),
    )
    op.create_table(
        "role_permission",
        sa.Column("role_id", sa.Integer, sa.ForeignKey("role.role_id", name="fk_role_permission_role_id_role"),
                  primary_key=True),
        sa.Column("permission", sa.String(60), primary_key=True),
    )
    op.create_table(
        "user",
        sa.Column("user_id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("username", sa.String(50), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("role_id", sa.Integer, sa.ForeignKey("role.role_id", name="fk_user_role_id_role"), nullable=False),
        sa.UniqueConstraint("username", name="uq_user_username"),
    )
    op.create_table(
        "auth_session",
        sa.Column("session_id", sa.Integer, primary_key=True),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("user.user_id", name="fk_auth_session_user_id_user"),
                  nullable=False),
        sa.Column("client", sa.String(10), nullable=False),
        sa.Column("created_at", TS, nullable=False),
        sa.Column("last_seen_at", TS, nullable=False),
        sa.Column("revoked_at", TS),
        sa.UniqueConstraint("token_hash", name="uq_auth_session_token_hash"),
        sa.CheckConstraint("client IN ('web', 'mobile')", name="ck_auth_session_client"),
    )
    op.create_index("ix_auth_session_user_id", "auth_session", ["user_id"])

    op.create_table(
        "machine",
        sa.Column("machine_id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(60), nullable=False),
        sa.Column("set_up_at", TS),
        sa.Column("set_up_by", sa.Integer, sa.ForeignKey("user.user_id", name="fk_machine_set_up_by_user")),
        sa.UniqueConstraint("name", name="uq_machine_name"),
    )

    op.create_table(
        "fabric_roll",
        sa.Column("roll_id", sa.Integer, primary_key=True),
        sa.Column("roll_code", sa.String(30), nullable=False),
        sa.Column("article_no", sa.String(50), nullable=False),
        sa.Column("lot_no", sa.String(50), nullable=False),
        sa.Column("length_m", sa.Numeric(9, 2), nullable=False),
        sa.Column("width_cm", sa.Numeric(7, 2), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="Registered"),
        sa.Column("added_at", TS, nullable=False),
        sa.Column("added_by", sa.Integer, sa.ForeignKey("user.user_id", name="fk_fabric_roll_added_by_user"),
                  nullable=False),
        sa.UniqueConstraint("roll_code", name="uq_fabric_roll_roll_code"),
        sa.CheckConstraint("status IN ('Registered','InInspection','Inspected','Stored','Disposed')",
                           name="ck_fabric_roll_status"),
        sa.CheckConstraint("length_m > 0", name="ck_fabric_roll_length_positive"),
        sa.CheckConstraint("width_cm > 0", name="ck_fabric_roll_width_positive"),
    )
    op.create_index("ix_fabric_roll_article_no", "fabric_roll", ["article_no"])
    op.create_index("ix_fabric_roll_lot_no", "fabric_roll", ["lot_no"])
    op.create_index("ix_fabric_roll_status", "fabric_roll", ["status"])

    op.create_table(
        "roll_history",
        sa.Column("history_id", sa.Integer, primary_key=True),
        sa.Column("type", sa.String(20), nullable=False),
        sa.Column("old_value", sa.String(100)),
        sa.Column("new_value", sa.String(100)),
        sa.Column("changed_at", TS, nullable=False),
        sa.Column("roll_id", sa.Integer, sa.ForeignKey("fabric_roll.roll_id", name="fk_roll_history_roll_id_fabric_roll"),
                  nullable=False),
        sa.Column("changed_by", sa.Integer, sa.ForeignKey("user.user_id", name="fk_roll_history_changed_by_user")),
        sa.CheckConstraint("type IN ('Registration','StatusChange','ResultChange','ReviewDecision','PlaceChange')",
                           name="ck_roll_history_type"),
    )
    op.create_index("ix_roll_history_roll_id", "roll_history", ["roll_id"])

    op.create_table(
        "inspection",
        sa.Column("inspection_id", sa.Integer, primary_key=True),
        sa.Column("scanned_at", TS, nullable=False),
        sa.Column("start_time", TS),
        sa.Column("end_time", TS),
        sa.Column("stop_reason", sa.String(20)),
        sa.Column("measured_length_m", sa.Numeric(9, 2)),
        sa.Column("status", sa.String(20), nullable=False, server_default="Ready"),
        sa.Column("is_counted", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("roll_id", sa.Integer, sa.ForeignKey("fabric_roll.roll_id", name="fk_inspection_roll_id_fabric_roll"),
                  nullable=False),
        sa.Column("machine_id", sa.Integer, sa.ForeignKey("machine.machine_id", name="fk_inspection_machine_id_machine"),
                  nullable=False),
        sa.Column("operator_id", sa.Integer, sa.ForeignKey("user.user_id", name="fk_inspection_operator_id_user"),
                  nullable=False),
        sa.CheckConstraint("status IN ('Ready','Running','Ended','Cancelled')", name="ck_inspection_status"),
        sa.CheckConstraint("stop_reason IS NULL OR stop_reason IN ('Finished','StoppedEarly')",
                           name="ck_inspection_stop_reason"),
    )
    op.create_index("ix_inspection_roll_id", "inspection", ["roll_id"])
    op.create_index("ix_inspection_machine_id", "inspection", ["machine_id"])
    op.create_index("uq_inspection_active_machine", "inspection", ["machine_id"], unique=True,
                    postgresql_where=ACTIVE, sqlite_where=ACTIVE)
    op.create_index("uq_inspection_active_roll", "inspection", ["roll_id"], unique=True,
                    postgresql_where=ACTIVE, sqlite_where=ACTIVE)

    op.create_table(
        "defect_type",
        sa.Column("defect_type_id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(60), nullable=False),
        sa.UniqueConstraint("name", name="uq_defect_type_name"),
    )
    op.create_table(
        "quality_rules",
        sa.Column("rules_id", sa.Integer, primary_key=True),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("min_confidence", sa.Numeric(4, 3), nullable=False),
        sa.Column("borderline_range", sa.Numeric(7, 2), nullable=False),
        sa.Column("alert_severity", sa.String(10), nullable=False),
        sa.Column("max_defect_rate", sa.Numeric(7, 2), nullable=False),
        sa.Column("length_margin_m", sa.Numeric(7, 2), nullable=False),
        sa.Column("start_date", TS, nullable=False),
        sa.Column("created_by", sa.Integer, sa.ForeignKey("user.user_id", name="fk_quality_rules_created_by_user"),
                  nullable=False),
        sa.UniqueConstraint("version", name="uq_quality_rules_version"),
        sa.CheckConstraint(f"alert_severity IN {SEV}", name="ck_quality_rules_alert_severity"),
        sa.CheckConstraint("min_confidence >= 0 AND min_confidence <= 1", name="ck_quality_rules_min_confidence"),
    )
    op.create_table(
        "point_rule",
        sa.Column("point_rule_id", sa.Integer, primary_key=True),
        sa.Column("min_size_cm", sa.Numeric(7, 2), nullable=False),
        sa.Column("max_size_cm", sa.Numeric(7, 2), nullable=False),
        sa.Column("severity", sa.String(10), nullable=False),
        sa.Column("points", sa.Integer, nullable=False),
        sa.Column("rules_id", sa.Integer,
                  sa.ForeignKey("quality_rules.rules_id", name="fk_point_rule_rules_id_quality_rules"), nullable=False),
        sa.Column("defect_type_id", sa.Integer,
                  sa.ForeignKey("defect_type.defect_type_id", name="fk_point_rule_defect_type_id_defect_type"),
                  nullable=False),
        sa.CheckConstraint(f"severity IN {SEV}", name="ck_point_rule_severity"),
    )
    op.create_index("ix_point_rule_rules_id", "point_rule", ["rules_id"])
    op.create_table(
        "grade_limit",
        sa.Column("grade_limit_id", sa.Integer, primary_key=True),
        sa.Column("grade", sa.String(10), nullable=False),
        sa.Column("max_points", sa.Numeric(7, 2), nullable=False),
        sa.Column("rules_id", sa.Integer,
                  sa.ForeignKey("quality_rules.rules_id", name="fk_grade_limit_rules_id_quality_rules"), nullable=False),
    )
    op.create_index("ix_grade_limit_rules_id", "grade_limit", ["rules_id"])
    op.create_table(
        "result",
        sa.Column("result_id", sa.Integer, primary_key=True),
        sa.Column("total_points", sa.Integer, nullable=False),
        sa.Column("grade", sa.String(10)),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("review_reason", sa.Text),
        sa.Column("graded_at", TS, nullable=False),
        sa.Column("inspection_id", sa.Integer,
                  sa.ForeignKey("inspection.inspection_id", name="fk_result_inspection_id_inspection"), nullable=False),
        sa.Column("rules_id", sa.Integer,
                  sa.ForeignKey("quality_rules.rules_id", name="fk_result_rules_id_quality_rules"), nullable=False),
        sa.UniqueConstraint("inspection_id", name="uq_result_inspection_id"),
        sa.CheckConstraint("status IN ('Accepted','Rejected','NeedsReview','Incomplete')", name="ck_result_status"),
    )


def downgrade() -> None:
    for t in ("result", "grade_limit", "point_rule", "quality_rules", "defect_type", "inspection",
              "roll_history", "fabric_roll", "machine", "auth_session", "user", "role_permission", "role"):
        op.drop_table(t)
