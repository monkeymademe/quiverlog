from datetime import date, datetime, timezone

from flask_login import UserMixin
from sqlalchemy import UniqueConstraint

from quiverlog.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    shooting_sessions = db.relationship(
        "ShootingSession",
        backref="user",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )


class ShootingSession(db.Model):
    __tablename__ = "shooting_sessions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(200))
    status = db.Column(db.String(20), nullable=False, default="active")  # active | completed
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    venue = db.Column(db.String(20), nullable=False, default="outdoor")  # indoor | outdoor

    target_size = db.Column(db.String(40), nullable=False)
    target_size_note = db.Column(db.String(200))
    distance_m = db.Column(db.Float, nullable=False)
    arrows_per_pass = db.Column(db.Integer, nullable=False)

    goal_type = db.Column(db.String(32), nullable=False)
    goal_value = db.Column(db.Float, nullable=False)

    session_date = db.Column(db.Date, nullable=False, default=date.today)

    passes = db.relationship(
        "Pass",
        backref="shooting_session",
        order_by="Pass.sequence",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    @property
    def label_with_date(self) -> str:
        base = (self.title or "").strip() or "Training"
        if self.session_date is None:
            return base
        return f"{base} — {self.session_date.strftime('%Y-%m-%d')}"


class Pass(db.Model):
    __tablename__ = "passes"
    __table_args__ = (UniqueConstraint("shooting_session_id", "sequence", name="uq_pass_session_seq"),)

    id = db.Column(db.Integer, primary_key=True)
    shooting_session_id = db.Column(
        db.Integer,
        db.ForeignKey("shooting_sessions.id"),
        nullable=False,
        index=True,
    )
    sequence = db.Column(db.Integer, nullable=False)
    arrows_planned = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    photo_path = db.Column(db.String(512))

    scores = db.relationship(
        "ArrowScore",
        backref="pass",
        order_by="ArrowScore.shot_index",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )


class ArrowScore(db.Model):
    __tablename__ = "arrow_scores"
    __table_args__ = (UniqueConstraint("pass_id", "shot_index", name="uq_arrow_pass_shot"),)

    id = db.Column(db.Integer, primary_key=True)
    pass_id = db.Column(db.Integer, db.ForeignKey("passes.id"), nullable=False, index=True)
    shot_index = db.Column(db.Integer, nullable=False)
    rings = db.Column(db.SmallInteger, nullable=False)
    is_inner_ten = db.Column(db.Boolean, nullable=False, default=False)
