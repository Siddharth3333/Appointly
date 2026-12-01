from datetime import datetime, timezone

from app.extensions import db


class Service(db.Model):
    __tablename__ = "services"

    id = db.Column(db.Integer, primary_key=True)

    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)

    duration_minutes = db.Column(db.Integer, nullable=False)

    price = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    currency = db.Column(db.String(3), nullable=False, default="INR")

    is_active = db.Column(db.Boolean, nullable=False, default=True)

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    owner = db.relationship("User", back_populates="services")

    appointments = db.relationship(
        "Appointment",
        back_populates="service"
    )

    def __repr__(self):
        return f"<Service {self.name}>"