from datetime import datetime, timezone
from flask import Blueprint, jsonify, request, session
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import Appointment, Reminder
from app.security.auth import login_required


reminders_bp = Blueprint(
    "reminders",
    __name__,
    url_prefix="/api/reminders"
)


# --------------------------------------------------
# HELPER: PARSE TIMEZONE-AWARE ISO DATETIME
# --------------------------------------------------

def parse_datetime(value):

    if not isinstance(value, str):
        return None

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if parsed.tzinfo is None:
            return None

        return parsed.astimezone(
            timezone.utc
        ).replace(tzinfo=None)

    except (ValueError, TypeError):
        return None


# --------------------------------------------------
# HELPER: FORMAT DATETIME
# --------------------------------------------------

def format_datetime(value):

    if value is None:
        return None

    return value.replace(
        tzinfo=timezone.utc
    ).isoformat().replace("+00:00", "Z")


# --------------------------------------------------
# HELPER: FIND APPOINTMENT BELONGING TO OWNER
# --------------------------------------------------

def get_valid_appointment(appointment_id, owner_id):

    return db.session.scalar(
        db.select(Appointment).where(
            Appointment.id == appointment_id,
            Appointment.owner_id == owner_id
        )
    )


# --------------------------------------------------
# HELPER: FIND REMINDER BELONGING TO OWNER
# --------------------------------------------------

def get_valid_reminder(reminder_id, owner_id):

    return db.session.scalar(
        db.select(Reminder)
        .join(Appointment)
        .where(
            Reminder.id == reminder_id,
            Appointment.owner_id == owner_id
        )
    )


# --------------------------------------------------
# HELPER: FORMAT REMINDER RESPONSE
# --------------------------------------------------

def format_reminder(reminder):

    return {
        "id": reminder.id,
        "appointment_id": reminder.appointment_id,
        "reminder_type": reminder.reminder_type,
        "scheduled_at": format_datetime(reminder.scheduled_at),
        "sent_at": format_datetime(reminder.sent_at),
        "status": reminder.status,
        "created_at": format_datetime(reminder.created_at)
    }


# --------------------------------------------------
# HELPER: VALIDATE REMINDER SCHEDULE
# --------------------------------------------------

def validate_schedule(appointment, scheduled_at):

    now = datetime.now(timezone.utc).replace(tzinfo=None)

    if scheduled_at <= now:
        return "Reminder must be scheduled in the future."

    if scheduled_at >= appointment.start_time:
        return "Reminder must be scheduled before the appointment."

    return None


# --------------------------------------------------
# GET: RETRIEVE ALL REMINDERS FOR OWNER
# --------------------------------------------------

@reminders_bp.get("/")
@login_required
def get_reminders():

    reminders = db.session.scalars(
        db.select(Reminder)
        .join(Appointment)
        .where(
            Appointment.owner_id == session["user_id"]
        )
        .order_by(Reminder.scheduled_at)
    ).all()

    return jsonify({
        "reminders": [
            format_reminder(reminder)
            for reminder in reminders
        ]
    }), 200


# --------------------------------------------------
# POST: CREATE REMINDER
# --------------------------------------------------

@reminders_bp.post("/")
@login_required
def create_reminder():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Request body must be valid JSON."
        }), 400

    appointment_id = data.get("appointment_id")
    reminder_type = data.get("reminder_type")
    scheduled_at = parse_datetime(
        data.get("scheduled_at")
    )

    # Validate appointment ID
    if (
        not isinstance(appointment_id, int)
        or isinstance(appointment_id, bool)
        or appointment_id <= 0
    ):
        return jsonify({
            "error": "A valid appointment_id is required."
        }), 400

    # Validate reminder type
    allowed_types = [
        "email",
        "sms",
        "whatsapp",
        "in_app"
    ]

    if (
        not isinstance(reminder_type, str)
        or reminder_type not in allowed_types
    ):
        return jsonify({
            "error": "Reminder type must be email, sms, whatsapp or in_app."
        }), 400

    # Validate scheduled timestamp
    if scheduled_at is None:
        return jsonify({
            "error": "scheduled_at must be a valid timezone-aware ISO 8601 timestamp."
        }), 400

    # Find appointment belonging to owner
    appointment = get_valid_appointment(
        appointment_id,
        session["user_id"]
    )

    if appointment is None:
        return jsonify({
            "error": "Appointment not found."
        }), 404

    # Cancelled appointments cannot have reminders
    if appointment.status == "cancelled":
        return jsonify({
            "error": "Reminders cannot be created for cancelled appointments."
        }), 409

    # Validate reminder schedule
    schedule_error = validate_schedule(
        appointment,
        scheduled_at
    )

    if schedule_error:
        return jsonify({
            "error": schedule_error
        }), 400

    reminder = Reminder(
        appointment_id=appointment.id,
        reminder_type=reminder_type,
        scheduled_at=scheduled_at,
        status="pending"
    )

    try:
        db.session.add(reminder)
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to create reminder."
        }), 500

    return jsonify({
        "message": "Reminder created successfully.",
        "reminder": format_reminder(reminder)
    }), 201


# --------------------------------------------------
# GET: RETRIEVE SPECIFIC REMINDER
# --------------------------------------------------

@reminders_bp.get("/<int:reminder_id>")
@login_required
def get_reminder(reminder_id):

    reminder = get_valid_reminder(
        reminder_id,
        session["user_id"]
    )

    if reminder is None:
        return jsonify({
            "error": "Reminder not found."
        }), 404

    return jsonify({
        "reminder": format_reminder(reminder)
    }), 200


# --------------------------------------------------
# PATCH: UPDATE REMINDER
# --------------------------------------------------

@reminders_bp.patch("/<int:reminder_id>")
@login_required
def update_reminder(reminder_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({
            "error": "Request body must contain valid JSON data."
        }), 400

    reminder = get_valid_reminder(
        reminder_id,
        session["user_id"]
    )

    if reminder is None:
        return jsonify({
            "error": "Reminder not found."
        }), 404

    if reminder.status != "pending":
        return jsonify({
            "error": "Only pending reminders can be updated."
        }), 409

    reminder_type = reminder.reminder_type
    scheduled_at = reminder.scheduled_at

    # Validate reminder type if supplied
    if "reminder_type" in data:

        reminder_type = data["reminder_type"]

        allowed_types = [
            "email",
            "sms",
            "whatsapp",
            "in_app"
        ]

        if (
            not isinstance(reminder_type, str)
            or reminder_type not in allowed_types
        ):
            return jsonify({
                "error": "Reminder type must be email, sms, whatsapp or in_app."
            }), 400

    # Validate schedule if supplied
    if "scheduled_at" in data:

        scheduled_at = parse_datetime(
            data["scheduled_at"]
        )

        if scheduled_at is None:
            return jsonify({
                "error": "scheduled_at must be a valid timezone-aware ISO 8601 timestamp."
            }), 400

    appointment = reminder.appointment

    if appointment.status == "cancelled":
        return jsonify({
            "error": "Reminders for cancelled appointments cannot be updated."
        }), 409

    schedule_error = validate_schedule(
        appointment,
        scheduled_at
    )

    if schedule_error:
        return jsonify({
            "error": schedule_error
        }), 400

    # Apply changes
    reminder.reminder_type = reminder_type
    reminder.scheduled_at = scheduled_at

    try:
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to update reminder."
        }), 500

    return jsonify({
        "message": "Reminder updated successfully.",
        "reminder": format_reminder(reminder)
    }), 200


# --------------------------------------------------
# PATCH: MARK REMINDER AS SENT
# --------------------------------------------------

@reminders_bp.patch("/<int:reminder_id>/mark-sent")
@login_required
def mark_reminder_sent(reminder_id):

    reminder = get_valid_reminder(
        reminder_id,
        session["user_id"]
    )

    if reminder is None:
        return jsonify({
            "error": "Reminder not found."
        }), 404

    if reminder.status == "sent":
        return jsonify({
            "message": "Reminder is already marked as sent.",
            "reminder": format_reminder(reminder)
        }), 200

    if reminder.status != "pending":
        return jsonify({
            "error": "Only pending reminders can be marked as sent."
        }), 409

    reminder.status = "sent"
    reminder.sent_at = datetime.now(timezone.utc).replace(
        tzinfo=None
    )

    try:
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to mark reminder as sent."
        }), 500

    return jsonify({
        "message": "Reminder marked as sent.",
        "reminder": format_reminder(reminder)
    }), 200


# --------------------------------------------------
# DELETE: DELETE REMINDER
# --------------------------------------------------

@reminders_bp.delete("/<int:reminder_id>")
@login_required
def delete_reminder(reminder_id):

    reminder = get_valid_reminder(
        reminder_id,
        session["user_id"]
    )

    if reminder is None:
        return jsonify({
            "error": "Reminder not found."
        }), 404

    try:
        db.session.delete(reminder)
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to delete reminder."
        }), 500

    return jsonify({
        "message": "Reminder deleted successfully."
    }), 200