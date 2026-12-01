from datetime import datetime, timezone

from flask import Blueprint, jsonify, request, session
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import BlockedTime
from app.security.auth import login_required


blocked_time_bp = Blueprint(
    "blocked_time",
    __name__,
    url_prefix="/api/blocked-time"
)


# Helper: Parse ISO datetime and normalize to UTC
def parse_datetime(value):

    if not isinstance(value, str):
        return None

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        # Require timezone information
        if parsed.tzinfo is None:
            return None

        # Convert to UTC and remove timezone info
        # SQLite does not reliably preserve timezone data
        return parsed.astimezone(
            timezone.utc
        ).replace(tzinfo=None)

    except ValueError:
        return None


# Helper: Format stored datetime as UTC ISO string
def format_datetime(value):

    return value.replace(
        tzinfo=timezone.utc
    ).isoformat().replace("+00:00", "Z")


# GET: Retrieve blocked periods
@blocked_time_bp.get("/")
@login_required
def get_blocked_times():

    blocked_times = db.session.scalars(
        db.select(BlockedTime)
        .where(BlockedTime.owner_id == session["user_id"])
        .order_by(BlockedTime.start_time)
    ).all()

    return jsonify({
        "blocked_times": [
            {
                "id": block.id,
                "start_time": format_datetime(block.start_time),
                "end_time": format_datetime(block.end_time),
                "reason": block.reason
            }
            for block in blocked_times
        ]
    }), 200


# POST: Create a blocked period
@blocked_time_bp.post("/")
@login_required
def create_blocked_time():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Request body must be valid JSON."
        }), 400

    start_time = parse_datetime(
        data.get("start_time")
    )

    end_time = parse_datetime(
        data.get("end_time")
    )

    reason = data.get("reason")

    # Validate timestamps
    if start_time is None or end_time is None:
        return jsonify({
            "error": "Start time and end time must be valid timezone-aware ISO 8601 timestamps."
        }), 400

    # Validate time range
    if start_time >= end_time:
        return jsonify({
            "error": "End time must be later than start time."
        }), 400

    # Validate reason
    if reason is not None:

        if not isinstance(reason, str):
            return jsonify({
                "error": "Reason must be a string."
            }), 400

        reason = reason.strip()

        if len(reason) > 255:
            return jsonify({
                "error": "Reason must not exceed 255 characters."
            }), 400

    # Check overlapping blocked periods
    overlapping_block = db.session.scalar(
        db.select(BlockedTime).where(
            BlockedTime.owner_id == session["user_id"],
            BlockedTime.start_time < end_time,
            BlockedTime.end_time > start_time
        )
    )

    if overlapping_block is not None:
        return jsonify({
            "error": "This blocked period overlaps with an existing blocked period."
        }), 409

    # Create blocked period
    block = BlockedTime(
        owner_id=session["user_id"],
        start_time=start_time,
        end_time=end_time,
        reason=reason
    )

    try:
        db.session.add(block)
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to create blocked period."
        }), 500

    return jsonify({
        "message": "Blocked period created successfully.",
        "blocked_time": {
            "id": block.id,
            "owner_id": block.owner_id,
            "start_time": format_datetime(block.start_time),
            "end_time": format_datetime(block.end_time),
            "reason": block.reason
        }
    }), 201


# PATCH: Update a blocked period
@blocked_time_bp.patch("/<int:block_id>")
@login_required
def update_blocked_time(block_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({
            "error": "Request body must contain valid JSON data."
        }), 400

    # Find block belonging to logged-in owner
    block = db.session.scalar(
        db.select(BlockedTime).where(
            BlockedTime.id == block_id,
            BlockedTime.owner_id == session["user_id"]
        )
    )

    if block is None:
        return jsonify({
            "error": "Blocked period not found."
        }), 404

    # Determine updated values
    start_time = block.start_time
    end_time = block.end_time
    reason = block.reason

    if "start_time" in data:

        start_time = parse_datetime(
            data["start_time"]
        )

        if start_time is None:
            return jsonify({
                "error": "Start time must be a valid timezone-aware ISO 8601 timestamp."
            }), 400

    if "end_time" in data:

        end_time = parse_datetime(
            data["end_time"]
        )

        if end_time is None:
            return jsonify({
                "error": "End time must be a valid timezone-aware ISO 8601 timestamp."
            }), 400

    if "reason" in data:

        reason = data["reason"]

        if reason is not None:

            if not isinstance(reason, str):
                return jsonify({
                    "error": "Reason must be a string."
                }), 400

            reason = reason.strip()

            if len(reason) > 255:
                return jsonify({
                    "error": "Reason must not exceed 255 characters."
                }), 400

    # Validate time range
    if start_time >= end_time:
        return jsonify({
            "error": "End time must be later than start time."
        }), 400

    # Check overlapping blocks excluding current block
    overlapping_block = db.session.scalar(
        db.select(BlockedTime).where(
            BlockedTime.owner_id == session["user_id"],
            BlockedTime.id != block_id,
            BlockedTime.start_time < end_time,
            BlockedTime.end_time > start_time
        )
    )

    if overlapping_block is not None:
        return jsonify({
            "error": "This blocked period overlaps with an existing blocked period."
        }), 409

    # Apply updates
    block.start_time = start_time
    block.end_time = end_time
    block.reason = reason

    try:
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to update blocked period."
        }), 500

    return jsonify({
        "message": "Blocked period updated successfully.",
        "blocked_time": {
            "id": block.id,
            "owner_id": block.owner_id,
            "start_time": format_datetime(block.start_time),
            "end_time": format_datetime(block.end_time),
            "reason": block.reason
        }
    }), 200


# DELETE: Remove a blocked period
@blocked_time_bp.delete("/<int:block_id>")
@login_required
def delete_blocked_time(block_id):

    block = db.session.scalar(
        db.select(BlockedTime).where(
            BlockedTime.id == block_id,
            BlockedTime.owner_id == session["user_id"]
        )
    )

    if block is None:
        return jsonify({
            "error": "Blocked period not found."
        }), 404

    try:
        db.session.delete(block)
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to delete blocked period."
        }), 500

    return jsonify({
        "message": "Blocked period deleted successfully."
    }), 200