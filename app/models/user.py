from datetime import datetime, timezone

from app.extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)

    business_name = db.Column(db.String(150))
    timezone = db.Column(db.String(100), nullable=False, default="Asia/Kolkata")

    is_active = db.Column(db.Boolean, nullable=False, default=True)

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    clients = db.relationship(
        "Client",
        back_populates="owner",
        cascade="all, delete-orphan"
    )

    services = db.relationship(
        "Service",
        back_populates="owner",
        cascade="all, delete-orphan"
    )

    appointments = db.relationship(
        "Appointment",
        back_populates="owner"
    )

    availabilities = db.relationship(
        "Availability",
        back_populates="owner",
        cascade="all, delete-orphan"
    )

    blocked_times = db.relationship(
        "BlockedTime",
        back_populates="owner",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<User {self.email}>"