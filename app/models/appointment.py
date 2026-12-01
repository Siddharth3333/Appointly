
from datetime import datetime, timezone
import secrets

from app.extensions import db


class Appointment(db.Model):
    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)

    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    client_id = db.Column(
        db.Integer,
        db.ForeignKey("clients.id"),
        nullable=False,
        index=True
    )

    service_id = db.Column(
        db.Integer,
        db.ForeignKey("services.id"),
        nullable=False,
        index=True
    )

    start_time = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        index=True
    )

    end_time = db.Column(
        db.DateTime(timezone=True),
        nullable=False
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="confirmed",
        index=True
    )

    booking_token = db.Column(
        db.String(64),
        unique=True,
        index=True,
        nullable=True,
        default=lambda: secrets.token_urlsafe(32)
    )

    notes = db.Column(db.Text)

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

    owner = db.relationship("User", back_populates="appointments")

    client = db.relationship("Client", back_populates="appointments")

    service = db.relationship("Service", back_populates="appointments")

    reminders = db.relationship(
        "Reminder",
        back_populates="appointment",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Appointment {self.id} - {self.status}>"
