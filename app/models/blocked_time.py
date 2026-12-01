from app.extensions import db


class BlockedTime(db.Model):
    __tablename__ = "blocked_times"

    id = db.Column(db.Integer, primary_key=True)

    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    start_time = db.Column(db.DateTime(timezone=True), nullable=False)
    end_time = db.Column(db.DateTime(timezone=True), nullable=False)

    reason = db.Column(db.String(255))

    owner = db.relationship("User", back_populates="blocked_times")

    def __repr__(self):
        return f"<BlockedTime {self.start_time} - {self.end_time}>"