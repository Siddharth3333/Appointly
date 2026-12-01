import re
from datetime import datetime

from flask import Blueprint, jsonify, request, session
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import Availability
from app.security.auth import login_required


availability_bp = Blueprint(
    "availability",
    __name__,
    url_prefix="/api/availability"
)


# GET: Retrieve weekly availability
@availability_bp.get("/")
@login_required
def get_availability():

    schedules = db.session.scalars(
        db.select(Availability)
        .where(Availability.owner_id == session["user_id"])
        .order_by(
            Availability.day_of_week,
            Availability.start_time
        )
    ).all()

    return jsonify({
        "availability": [
            {
                "id": schedule.id,
                "day_of_week": schedule.day_of_week,
                "start_time": schedule.start_time.strftime("%H:%M"),
                "end_time": schedule.end_time.strftime("%H:%M"),
                "is_active": schedule.is_active
            }
            for schedule in schedules
        ]
    }), 200


# POST: Create weekly availability
@availability_bp.post("/")
@login_required
def create_availability():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Request body must be valid JSON."
        }), 400

    day_of_week = data.get("day_of_week")
    start_time = data.get("start_time")
    end_time = data.get("end_time")

    # Validate day of week
    if (
        isinstance(day_of_week, bool)
        or not isinstance(day_of_week, int)
        or day_of_week < 0
        or day_of_week > 6
    ):
        return jsonify({
            "error": "Day of week must be an integer between 0 and 6."
        }), 400

    # Validate time format
    time_pattern = r"^\d{2}:\d{2}$"

    if (
        not isinstance(start_time, str)
        or not re.fullmatch(time_pattern, start_time)
        or not isinstance(end_time, str)
        or not re.fullmatch(time_pattern, end_time)
    ):
        return jsonify({
            "error": "Times must be in HH:MM format."
        }), 400

    try:
        start_time = datetime.strptime(
            start_time, "%H:%M"
        ).time()

        end_time = datetime.strptime(
            end_time, "%H:%M"
        ).time()

    except ValueError:
        return jsonify({
            "error": "Invalid time values."
        }), 400

    # Validate time range
    if start_time >= end_time:
        return jsonify({
            "error": "End time must be later than start time."
        }), 400

    # Check overlapping schedules
    overlapping_schedule = db.session.scalar(
        db.select(Availability).where(
            Availability.owner_id == session["user_id"],
            Availability.day_of_week == day_of_week,
            Availability.is_active == True,
            Availability.start_time < end_time,
            Availability.end_time > start_time
        )
    )

    if overlapping_schedule is not None:
        return jsonify({
            "error": "This schedule overlaps with an existing availability."
        }), 409

    # Create schedule
    schedule = Availability(
        owner_id=session["user_id"],
        day_of_week=day_of_week,
        start_time=start_time,
        end_time=end_time
    )

    try:
        db.session.add(schedule)
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to create availability."
        }), 500

    return jsonify({
        "message": "Availability created successfully.",
        "availability": {
            "id": schedule.id,
            "owner_id": schedule.owner_id,
            "day_of_week": schedule.day_of_week,
            "start_time": schedule.start_time.strftime("%H:%M"),
            "end_time": schedule.end_time.strftime("%H:%M"),
            "is_active": schedule.is_active
        }
    }), 201

# PATCH: Update an existing availability schedule
@availability_bp.patch("/<int:availability_id>")
@login_required
def update_availability(availability_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({
            "error": "Request body must contain valid JSON data."
        }), 400

    # Find schedule belonging to the logged-in owner
    schedule = db.session.scalar(
        db.select(Availability).where(
            Availability.id == availability_id,
            Availability.owner_id == session["user_id"]
        )
    )

    if schedule is None:
        return jsonify({
            "error": "Availability not found."
        }), 404

    # Determine updated values
    day_of_week = data.get(
        "day_of_week", schedule.day_of_week
    )

    start_time = data.get(
        "start_time",
        schedule.start_time.strftime("%H:%M")
    )

    end_time = data.get(
        "end_time",
        schedule.end_time.strftime("%H:%M")
    )

    # Validate weekday
    if (
        isinstance(day_of_week, bool)
        or not isinstance(day_of_week, int)
        or day_of_week < 0
        or day_of_week > 6
    ):
        return jsonify({
            "error": "Day of week must be an integer between 0 and 6."
        }), 400

    # Validate time format
    time_pattern = r"^\d{2}:\d{2}$"

    if (
        not isinstance(start_time, str)
        or not re.fullmatch(time_pattern, start_time)
        or not isinstance(end_time, str)
        or not re.fullmatch(time_pattern, end_time)
    ):
        return jsonify({
            "error": "Times must be in HH:MM format."
        }), 400

    # Convert times
    try:
        start_time = datetime.strptime(
            start_time, "%H:%M"
        ).time()

        end_time = datetime.strptime(
            end_time, "%H:%M"
        ).time()

    except ValueError:
        return jsonify({
            "error": "Invalid time values."
        }), 400

    # Validate time range
    if start_time >= end_time:
        return jsonify({
            "error": "End time must be later than start time."
        }), 400

    # Check for overlaps excluding the schedule being updated
    overlapping_schedule = db.session.scalar(
        db.select(Availability).where(
            Availability.owner_id == session["user_id"],
            Availability.day_of_week == day_of_week,
            Availability.is_active == True,
            Availability.id != availability_id,
            Availability.start_time < end_time,
            Availability.end_time > start_time
        )
    )

    if overlapping_schedule is not None:
        return jsonify({
            "error": "This schedule overlaps with an existing availability."
        }), 409

    # Apply updates
    schedule.day_of_week = day_of_week
    schedule.start_time = start_time
    schedule.end_time = end_time

    try:
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to update availability."
        }), 500

    return jsonify({
        "message": "Availability updated successfully.",
        "availability": {
            "id": schedule.id,
            "owner_id": schedule.owner_id,
            "day_of_week": schedule.day_of_week,
            "start_time": schedule.start_time.strftime("%H:%M"),
            "end_time": schedule.end_time.strftime("%H:%M"),
            "is_active": schedule.is_active
        }
    }), 200

# DELETE: Deactivate an availability schedule
@availability_bp.delete("/<int:availability_id>")
@login_required
def deactivate_availability(availability_id):

    schedule = db.session.scalar(
        db.select(Availability).where(
            Availability.id == availability_id,
            Availability.owner_id == session["user_id"]
        )
    )

    if schedule is None:
        return jsonify({
            "error": "Availability not found."
        }), 404

    if not schedule.is_active:
        return jsonify({
            "message": "Availability is already inactive."
        }), 200

    schedule.is_active = False

    try:
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to deactivate availability."
        }), 500

    return jsonify({
        "message": "Availability deactivated successfully.",
        "availability": {
            "id": schedule.id,
            "day_of_week": schedule.day_of_week,
            "is_active": schedule.is_active
        }
    }), 200

# PUT: Reactivate an availability schedule
@availability_bp.put("/<int:availability_id>/reactivate")
@login_required
def reactivate_availability(availability_id):

    schedule = db.session.scalar(
        db.select(Availability).where(
            Availability.id == availability_id,
            Availability.owner_id == session["user_id"]
        )
    )

    if schedule is None:
        return jsonify({
            "error": "Availability not found."
        }), 404

    if schedule.is_active:
        return jsonify({
            "message": "Availability is already active."
        }), 200

    # Check for overlapping active schedules
    overlapping_schedule = db.session.scalar(
        db.select(Availability).where(
            Availability.owner_id == session["user_id"],
            Availability.day_of_week == schedule.day_of_week,
            Availability.is_active == True,
            Availability.id != availability_id,
            Availability.start_time < schedule.end_time,
            Availability.end_time > schedule.start_time
        )
    )

    if overlapping_schedule is not None:
        return jsonify({
            "error": "Cannot reactivate because this schedule overlaps with an existing availability."
        }), 409

    schedule.is_active = True

    try:
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to reactivate availability."
        }), 500

    return jsonify({
        "message": "Availability reactivated successfully.",
        "availability": {
            "id": schedule.id,
            "day_of_week": schedule.day_of_week,
            "start_time": schedule.start_time.strftime("%H:%M"),
            "end_time": schedule.end_time.strftime("%H:%M"),
            "is_active": schedule.is_active
        }
    }), 200