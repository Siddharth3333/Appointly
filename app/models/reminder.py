from datetime import datetime, timezone

from app.extensions import db


class Reminder(db.Model):
    __tablename__ = "reminders"

    id = db.Column(db.Integer, primary_key=True)

    appointment_id = db.Column(
        db.Integer,
        db.ForeignKey("appointments.id"),
        nullable=False
    )

    reminder_type = db.Column(db.String(50), nullable=False)

    scheduled_at = db.Column(db.DateTime(timezone=True), nullable=False)
    sent_at = db.Column(db.DateTime(timezone=True))

    status = db.Column(db.String(50), nullable=False, default="pending")

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    appointment = db.relationship("Appointment", back_populates="reminders")

    def __repr__(self):
        return f"<Reminder {self.reminder_type}: {self.status}>"