from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from flask import Blueprint, jsonify, request, session
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import Appointment, Availability, BlockedTime, Client, Service, User
from app.security.auth import login_required


appointments_bp = Blueprint(
    "appointments",
    __name__,
    url_prefix="/api/appointments"
)


# Helper: Parse timezone-aware ISO datetime and normalize to UTC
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


# Helper: Format stored UTC datetime as ISO string
def format_datetime(value):

    return value.replace(
        tzinfo=timezone.utc
    ).isoformat().replace("+00:00", "Z")


# Helper: Format appointment response
def format_appointment(appointment):

    return {
        "id": appointment.id,
        "owner_id": appointment.owner_id,
        "client_id": appointment.client_id,
        "client_name": appointment.client.name,
        "service_id": appointment.service_id,
        "service_name": appointment.service.name,
        "service_duration_minutes": appointment.service.duration_minutes,
        "service_price": str(appointment.service.price),
        "currency": appointment.service.currency,
        "start_time": format_datetime(appointment.start_time),
        "end_time": format_datetime(appointment.end_time),
        "status": appointment.status,
        "notes": appointment.notes,
        "created_at": format_datetime(appointment.created_at),
        "updated_at": format_datetime(appointment.updated_at)
    }


# Helper: Check whether an appointment fits working availability
def check_availability(owner, start_time, end_time):

    try:
        business_timezone = ZoneInfo(owner.timezone)

    except ZoneInfoNotFoundError:
        return False

    # Convert UTC timestamps to business-local time
    local_start = start_time.replace(
        tzinfo=timezone.utc
    ).astimezone(business_timezone)

    local_end = end_time.replace(
        tzinfo=timezone.utc
    ).astimezone(business_timezone)

    # Appointments crossing a local calendar day
    # are not supported by a single daily availability slot
    if local_start.date() != local_end.date():
        return False

    weekday = local_start.weekday()

    # Retrieve active schedules for this weekday
    schedules = db.session.scalars(
        db.select(Availability).where(
            Availability.owner_id == owner.id,
            Availability.day_of_week == weekday,
            Availability.is_active == True
        )
    ).all()

    # Check whether the entire appointment fits
    for schedule in schedules:

        if (
            local_start.time().replace(tzinfo=None)
            >= schedule.start_time
            and
            local_end.time().replace(tzinfo=None)
            <= schedule.end_time
        ):
            return True

    return False


# Helper: Check blocked periods
def check_blocked_time(owner_id, start_time, end_time):

    blocked = db.session.scalar(
        db.select(BlockedTime).where(
            BlockedTime.owner_id == owner_id,
            BlockedTime.start_time < end_time,
            BlockedTime.end_time > start_time
        )
    )

    return blocked is not None


# Helper: Check appointment conflicts
def check_appointment_conflict(
    owner_id,
    start_time,
    end_time,
    exclude_appointment_id=None
):

    query = db.select(Appointment).where(
        Appointment.owner_id == owner_id,
        Appointment.status != "cancelled",
        Appointment.start_time < end_time,
        Appointment.end_time > start_time
    )

    if exclude_appointment_id is not None:

        query = query.where(
            Appointment.id != exclude_appointment_id
        )

    conflict = db.session.scalar(query)

    return conflict is not None


# Helper: Validate client ownership
def get_valid_client(client_id, owner_id):

    return db.session.scalar(
        db.select(Client).where(
            Client.id == client_id,
            Client.owner_id == owner_id
        )
    )


# Helper: Validate service ownership and active status
def get_valid_service(service_id, owner_id):

    return db.session.scalar(
        db.select(Service).where(
            Service.id == service_id,
            Service.owner_id == owner_id,
            Service.is_active == True
        )
    )


# Helper: Validate booking conditions
def validate_booking(owner, client_id, service_id, start_time):

    # Validate client
    client = get_valid_client(
        client_id,
        owner.id
    )

    if client is None:
        return None, None, "Client not found."

    # Validate active service
    service = get_valid_service(
        service_id,
        owner.id
    )

    if service is None:
        return None, None, "Active service not found."

    # Determine appointment end time from service duration
    end_time = start_time + timedelta(
        minutes=service.duration_minutes
    )

    # Validate working availability
    if not check_availability(
        owner,
        start_time,
        end_time
    ):
        return None, None, "Appointment is outside the owner's availability."

    # Validate blocked time
    if check_blocked_time(
        owner.id,
        start_time,
        end_time
    ):
        return None, None, "Appointment overlaps with blocked time."

    # Validate appointment conflicts
    if check_appointment_conflict(
        owner.id,
        start_time,
        end_time
    ):
        return None, None, "Appointment overlaps with another appointment."

    return client, service, None


# GET: Retrieve appointments with optional filters
@appointments_bp.get("/")
@login_required
def get_appointments():

    query = db.select(Appointment).where(
        Appointment.owner_id == session["user_id"]
    )

    # Filter by status
    status = request.args.get("status")

    if status:
        allowed_statuses = {
            "confirmed",
            "cancelled",
            "completed"
        }

        if status not in allowed_statuses:
            return jsonify({
                "error": "Invalid status filter."
            }), 400

        query = query.where(
            Appointment.status == status
        )

    # Filter by service ID
    service_id = request.args.get("service_id")

    if service_id is not None:

        try:
            service_id = int(service_id)

            if service_id <= 0:
                raise ValueError

        except (ValueError, TypeError):
            return jsonify({
                "error": "A valid service_id is required."
            }), 400

        query = query.where(
            Appointment.service_id == service_id
        )

    # Filter by date
    date = request.args.get("date")

    if date:

        try:
            filter_date = datetime.strptime(
                date,
                "%Y-%m-%d"
            ).date()

        except ValueError:
            return jsonify({
                "error": "Date must use YYYY-MM-DD format."
            }), 400

        query = query.where(
            Appointment.start_time >= datetime.combine(
                filter_date,
                datetime.min.time()
            ),
            Appointment.start_time < datetime.combine(
                filter_date + timedelta(days=1),
                datetime.min.time()
            )
        )

    appointments = db.session.scalars(
        query.order_by(Appointment.start_time)
    ).all()

    return jsonify({
        "appointments": [
            format_appointment(appointment)
            for appointment in appointments
        ],
        "count": len(appointments)
    }), 200


# POST: Book a new appointment
@appointments_bp.post("/")
@login_required
def create_appointment():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Request body must be valid JSON."
        }), 400

    client_id = data.get("client_id")
    service_id = data.get("service_id")
    start_time = parse_datetime(
        data.get("start_time")
    )
    notes = data.get("notes")

    # Validate IDs
    if (
        not isinstance(client_id, int)
        or isinstance(client_id, bool)
        or client_id <= 0
    ):
        return jsonify({
            "error": "A valid client_id is required."
        }), 400

    if (
        not isinstance(service_id, int)
        or isinstance(service_id, bool)
        or service_id <= 0
    ):
        return jsonify({
            "error": "A valid service_id is required."
        }), 400

    # Validate timestamp
    if start_time is None:
        return jsonify({
            "error": "Start time must be a valid timezone-aware ISO 8601 timestamp."
        }), 400

    # Validate notes
    if notes is not None and not isinstance(notes, str):
        return jsonify({
            "error": "Notes must be a string."
        }), 400

    owner = db.session.get(
        User,
        session["user_id"]
    )

    if owner is None or not owner.is_active:
        return jsonify({
            "error": "Owner not found or inactive."
        }), 404

    # Validate booking conditions
    client_record, service, error = validate_booking(
        owner,
        client_id,
        service_id,
        start_time
    )

    if error:
        return jsonify({
            "error": error
        }), 409

    end_time = start_time + timedelta(
        minutes=service.duration_minutes
    )

    # Create appointment
    appointment = Appointment(
        owner_id=owner.id,
        client_id=client_record.id,
        service_id=service.id,
        start_time=start_time,
        end_time=end_time,
        status="confirmed",
        notes=notes
    )

    try:
        db.session.add(appointment)
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to create appointment."
        }), 500

    return jsonify({
        "message": "Appointment booked successfully.",
        "appointment": format_appointment(appointment)
    }), 201


# GET: Retrieve a specific appointment
@appointments_bp.get("/<int:appointment_id>")
@login_required
def get_appointment(appointment_id):

    appointment = db.session.scalar(
        db.select(Appointment).where(
            Appointment.id == appointment_id,
            Appointment.owner_id == session["user_id"]
        )
    )

    if appointment is None:
        return jsonify({
            "error": "Appointment not found."
        }), 404

    return jsonify({
        "appointment": format_appointment(appointment)
    }), 200


# PATCH: Update or reschedule an appointment
@appointments_bp.patch("/<int:appointment_id>")
@login_required
def update_appointment(appointment_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({
            "error": "Request body must contain valid JSON data."
        }), 400

    # Find appointment belonging to owner
    appointment = db.session.scalar(
        db.select(Appointment).where(
            Appointment.id == appointment_id,
            Appointment.owner_id == session["user_id"]
        )
    )

    if appointment is None:
        return jsonify({
            "error": "Appointment not found."
        }), 404

    if appointment.status == "cancelled":
        return jsonify({
            "error": "Cancelled appointments cannot be updated."
        }), 409

    # Determine new values
    client_id = appointment.client_id
    service_id = appointment.service_id
    start_time = appointment.start_time
    notes = appointment.notes

    # Validate client ID if supplied
    if "client_id" in data:

        client_id = data["client_id"]

        if (
            not isinstance(client_id, int)
            or isinstance(client_id, bool)
            or client_id <= 0
        ):
            return jsonify({
                "error": "A valid client_id is required."
            }), 400

    # Validate service ID if supplied
    if "service_id" in data:

        service_id = data["service_id"]

        if (
            not isinstance(service_id, int)
            or isinstance(service_id, bool)
            or service_id <= 0
        ):
            return jsonify({
                "error": "A valid service_id is required."
            }), 400

    # Validate start time if supplied
    if "start_time" in data:

        start_time = parse_datetime(
            data["start_time"]
        )

        if start_time is None:
            return jsonify({
                "error": "Start time must be a valid timezone-aware ISO 8601 timestamp."
            }), 400

    # Validate notes
    if "notes" in data:

        notes = data["notes"]

        if notes is not None and not isinstance(notes, str):
            return jsonify({
                "error": "Notes must be a string."
            }), 400

    owner = db.session.get(
        User,
        session["user_id"]
    )

    if owner is None or not owner.is_active:
        return jsonify({
            "error": "Owner not found or inactive."
        }), 404

    # Validate client
    client_record = get_valid_client(
        client_id,
        owner.id
    )

    if client_record is None:
        return jsonify({
            "error": "Client not found."
        }), 404

    # Validate service
    service = get_valid_service(
        service_id,
        owner.id
    )

    if service is None:
        return jsonify({
            "error": "Active service not found."
        }), 404

    end_time = start_time + timedelta(
        minutes=service.duration_minutes
    )

    # Validate availability
    if not check_availability(
        owner,
        start_time,
        end_time
    ):
        return jsonify({
            "error": "Appointment is outside the owner's availability."
        }), 409

    # Validate blocked time
    if check_blocked_time(
        owner.id,
        start_time,
        end_time
    ):
        return jsonify({
            "error": "Appointment overlaps with blocked time."
        }), 409

    # Validate appointment conflicts excluding this appointment
    if check_appointment_conflict(
        owner.id,
        start_time,
        end_time,
        exclude_appointment_id=appointment.id
    ):
        return jsonify({
            "error": "Appointment overlaps with another appointment."
        }), 409

    # Apply changes
    appointment.client_id = client_record.id
    appointment.service_id = service.id
    appointment.start_time = start_time
    appointment.end_time = end_time
    appointment.notes = notes

    try:
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to update appointment."
        }), 500

    return jsonify({
        "message": "Appointment updated successfully.",
        "appointment": format_appointment(appointment)
    }), 200


# PATCH: Cancel an appointment
@appointments_bp.patch("/<int:appointment_id>/cancel")
@login_required
def cancel_appointment(appointment_id):

    appointment = db.session.scalar(
        db.select(Appointment).where(
            Appointment.id == appointment_id,
            Appointment.owner_id == session["user_id"]
        )
    )

    if appointment is None:
        return jsonify({
            "error": "Appointment not found."
        }), 404

    if appointment.status == "cancelled":
        return jsonify({
            "message": "Appointment is already cancelled."
        }), 200

    appointment.status = "cancelled"

    try:
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to cancel appointment."
        }), 500

    return jsonify({
        "message": "Appointment cancelled successfully.",
        "appointment": format_appointment(appointment)
    }), 200

# PATCH: Mark appointment as completed
@appointments_bp.patch("/<int:appointment_id>/complete")
@login_required
def complete_appointment(appointment_id):

    appointment = db.session.scalar(
        db.select(Appointment).where(
            Appointment.id == appointment_id,
            Appointment.owner_id == session["user_id"]
        )
    )

    if appointment is None:
        return jsonify({
            "error": "Appointment not found."
        }), 404

    if appointment.status == "cancelled":
        return jsonify({
            "error": "Cancelled appointments cannot be completed."
        }), 409

    if appointment.status == "completed":
        return jsonify({
            "message": "Appointment is already completed."
        }), 200

    appointment.status = "completed"

    try:
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to mark appointment as completed."
        }), 500

    return jsonify({
        "message": "Appointment marked as completed.",
        "appointment": format_appointment(appointment)
    }), 200