from datetime import datetime, timezone, timedelta, time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from flask import Blueprint, jsonify, request
from sqlalchemy.exc import SQLAlchemyError

from app.services.email_service import send_email
from app.services.email_templates import booking_confirmation_email, cancellation_confirmation_email

from app.extensions import db
from app.models import (
    User,
    Service,
    Client,
    Appointment,
    Availability,
    BlockedTime
)


public_bp = Blueprint(
    "public",
    __name__,
    url_prefix="/api/public"
)


# -------------------------
# HELPER FUNCTIONS
# -------------------------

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


def format_datetime(value):

    return value.replace(
        tzinfo=timezone.utc
    ).isoformat().replace("+00:00", "Z")


def get_active_owner(owner_id):

    owner = db.session.get(User, owner_id)

    if owner is None or not owner.is_active:
        return None

    return owner


def get_active_service(service_id, owner_id):

    return db.session.scalar(
        db.select(Service).where(
            Service.id == service_id,
            Service.owner_id == owner_id,
            Service.is_active == True
        )
    )


def check_availability(owner, start_time, end_time):

    try:
        business_timezone = ZoneInfo(owner.timezone)

    except ZoneInfoNotFoundError:
        return False

    local_start = start_time.replace(
        tzinfo=timezone.utc
    ).astimezone(business_timezone)

    local_end = end_time.replace(
        tzinfo=timezone.utc
    ).astimezone(business_timezone)

    if local_start.date() != local_end.date():
        return False

    weekday = local_start.weekday()

    schedules = db.session.scalars(
        db.select(Availability).where(
            Availability.owner_id == owner.id,
            Availability.day_of_week == weekday,
            Availability.is_active == True
        )
    ).all()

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


def check_blocked_time(owner_id, start_time, end_time):

    blocked = db.session.scalar(
        db.select(BlockedTime).where(
            BlockedTime.owner_id == owner_id,
            BlockedTime.start_time < end_time,
            BlockedTime.end_time > start_time
        )
    )

    return blocked is not None


def check_appointment_conflict(
    owner_id,
    start_time,
    end_time
):

    conflict = db.session.scalar(
        db.select(Appointment).where(
            Appointment.owner_id == owner_id,
            Appointment.status != "cancelled",
            Appointment.start_time < end_time,
            Appointment.end_time > start_time
        )
    )

    return conflict is not None


def validate_public_booking(
    owner,
    service,
    start_time
):

    end_time = start_time + timedelta(
        minutes=service.duration_minutes
    )

    # Reject appointments in the past
    if start_time <= datetime.now(timezone.utc).replace(
        tzinfo=None
    ):
        return None, "Appointments cannot be booked in the past."

    # Validate availability
    if not check_availability(
        owner,
        start_time,
        end_time
    ):
        return None, "Appointment is outside business hours."

    # Validate blocked time
    if check_blocked_time(
        owner.id,
        start_time,
        end_time
    ):
        return None, "Appointment overlaps with blocked time."

    # Validate appointment conflicts
    if check_appointment_conflict(
        owner.id,
        start_time,
        end_time
    ):
        return None, "Appointment slot is already booked."

    return end_time, None


# -------------------------
# PUBLIC BUSINESS PROFILE
# -------------------------

@public_bp.get("/business/<int:owner_id>")
def get_public_business(owner_id):

    owner = get_active_owner(owner_id)

    if owner is None:
        return jsonify({
            "error": "Business not found."
        }), 404

    return jsonify({
        "business": {
            "id": owner.id,
            "name": owner.business_name or owner.name,
            "timezone": owner.timezone
        }
    }), 200


# -------------------------
# PUBLIC SERVICES
# -------------------------

@public_bp.get("/business/<int:owner_id>/services")
def get_public_services(owner_id):

    owner = get_active_owner(owner_id)

    if owner is None:
        return jsonify({
            "error": "Business not found."
        }), 404

    services = db.session.scalars(
        db.select(Service).where(
            Service.owner_id == owner.id,
            Service.is_active == True
        ).order_by(Service.name)
    ).all()

    return jsonify({
        "services": [
            {
                "id": service.id,
                "name": service.name,
                "description": service.description,
                "duration_minutes": service.duration_minutes,
                "price": str(service.price),
                "currency": service.currency
            }
            for service in services
        ]
    }), 200


# -------------------------
# AVAILABLE BOOKING SLOTS
# -------------------------

@public_bp.get("/business/<int:owner_id>/slots")
def get_public_slots(owner_id):

    owner = get_active_owner(owner_id)

    if owner is None:
        return jsonify({
            "error": "Business not found."
        }), 404

    service_id = request.args.get("service_id")
    date_value = request.args.get("date")

    if not service_id or not date_value:
        return jsonify({
            "error": "service_id and date are required."
        }), 400

    try:
        service_id = int(service_id)

        if service_id <= 0:
            raise ValueError

    except (ValueError, TypeError):
        return jsonify({
            "error": "Invalid service_id."
        }), 400

    try:
        requested_date = datetime.strptime(
            date_value,
            "%Y-%m-%d"
        ).date()

    except (ValueError, TypeError):
        return jsonify({
            "error": "Date must use YYYY-MM-DD format."
        }), 400

    service = get_active_service(
        service_id,
        owner.id
    )

    if service is None:
        return jsonify({
            "error": "Active service not found."
        }), 404

    try:
        business_timezone = ZoneInfo(owner.timezone)

    except ZoneInfoNotFoundError:
        return jsonify({
            "error": "Business timezone is invalid."
        }), 500

    weekday = requested_date.weekday()

    schedules = db.session.scalars(
        db.select(Availability).where(
            Availability.owner_id == owner.id,
            Availability.day_of_week == weekday,
            Availability.is_active == True
        ).order_by(Availability.start_time)
    ).all()

    slots = []

    now_utc = datetime.now(timezone.utc)

    for schedule in schedules:

        slot_start_local = datetime.combine(
            requested_date,
            schedule.start_time
        )

        schedule_end_local = datetime.combine(
            requested_date,
            schedule.end_time
        )

        while (
            slot_start_local + timedelta(
                minutes=service.duration_minutes
            ) <= schedule_end_local
        ):

            slot_end_local = slot_start_local + timedelta(
                minutes=service.duration_minutes
            )

            start_utc = slot_start_local.replace(
                tzinfo=business_timezone
            ).astimezone(timezone.utc)

            end_utc = slot_end_local.replace(
                tzinfo=business_timezone
            ).astimezone(timezone.utc)

            start_naive = start_utc.replace(tzinfo=None)
            end_naive = end_utc.replace(tzinfo=None)

            if start_utc > now_utc:

                if not check_blocked_time(
                    owner.id,
                    start_naive,
                    end_naive
                ):

                    if not check_appointment_conflict(
                        owner.id,
                        start_naive,
                        end_naive
                    ):

                        slots.append(
                            start_utc.isoformat().replace(
                                "+00:00",
                                "Z"
                            )
                        )

            # Generate slots every 15 minutes
            slot_start_local += timedelta(minutes=15)

    return jsonify({
        "date": date_value,
        "timezone": owner.timezone,
        "service_id": service.id,
        "slots": slots
    }), 200


# -------------------------
# PUBLIC BOOKING
# -------------------------

@public_bp.post("/business/<int:owner_id>/book")
def create_public_booking(owner_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Request body must be valid JSON."
        }), 400

    name = data.get("name")
    email = data.get("email")
    phone = data.get("phone")
    service_id = data.get("service_id")
    start_time = parse_datetime(
        data.get("start_time")
    )
    notes = data.get("notes")

    # Validate customer name
    if (
        not isinstance(name, str)
        or not name.strip()
        or len(name.strip()) > 120
    ):
        return jsonify({
            "error": "A valid customer name is required."
        }), 400

    name = name.strip()

    # Validate email
    if (
        not isinstance(email, str)
        or not email.strip()
        or "@" not in email
        or len(email.strip()) > 255
    ):
        return jsonify({
            "error": "A valid email is required."
        }), 400

    email = email.strip().lower()

    # Validate phone
    if phone is not None:

        if (
            not isinstance(phone, str)
            or len(phone) > 30
        ):
            return jsonify({
                "error": "Invalid phone number."
            }), 400

        phone = phone.strip()

    # Validate service ID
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
            "error": "Start time must be timezone-aware ISO 8601."
        }), 400

    # Validate notes
    if notes is not None and not isinstance(notes, str):
        return jsonify({
            "error": "Notes must be a string."
        }), 400

    owner = get_active_owner(owner_id)

    if owner is None:
        return jsonify({
            "error": "Business not found."
        }), 404

    service = get_active_service(
        service_id,
        owner.id
    )

    if service is None:
        return jsonify({
            "error": "Active service not found."
        }), 404

    # Validate booking conditions
    end_time, error = validate_public_booking(
        owner,
        service,
        start_time
    )

    if error:
        return jsonify({
            "error": error
        }), 409

    # Find or create client for this business
    client = db.session.scalar(
        db.select(Client).where(
            Client.owner_id == owner.id,
            Client.email == email
        )
    )

    if client is None:

        client = Client(
            owner_id=owner.id,
            name=name,
            email=email,
            phone=phone,
            notes=None
        )

        db.session.add(client)

    else:

        client.name = name

        if phone is not None:
            client.phone = phone

    # Create appointment
    appointment = Appointment(
        owner_id=owner.id,
        client=client,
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

    # Send booking confirmation email
    email_html = booking_confirmation_email(
        customer_name=client.name,
        business_name=owner.business_name or owner.name,
        service_name=service.name,
        start_time=format_datetime(appointment.start_time),
        end_time=format_datetime(appointment.end_time)
    )

    send_email(
        to_email=client.email,
        subject=f"Appointment Confirmed - {service.name}",
        html_content=email_html
    )

    return jsonify({
        "message": "Appointment booked successfully.",
        "appointment": {
            "id": appointment.id,
            "business_name": owner.business_name or owner.name,
            "service_name": service.name,
            "customer_name": client.name,
            "start_time": format_datetime(
                appointment.start_time
            ),
            "end_time": format_datetime(
                appointment.end_time
            ),
            "status": appointment.status
        }
    }), 201

# -------------------------
# SECURE PUBLIC BOOKING LOOKUP
# -------------------------

@public_bp.get("/booking/<string:booking_token>")
def lookup_public_booking(booking_token):

    appointment = db.session.scalar(
        db.select(Appointment).where(
            Appointment.booking_token == booking_token
        )
    )

    if appointment is None:
        return jsonify({
            "error": "Booking not found."
        }), 404

    return jsonify({
        "appointment": {
            "id": appointment.id,
            "business_name": (
                appointment.owner.business_name
                or appointment.owner.name
            ),
            "service_name": appointment.service.name,
            "start_time": format_datetime(
                appointment.start_time
            ),
            "end_time": format_datetime(
                appointment.end_time
            ),
            "status": appointment.status
        }
    }), 200


# -------------------------
# SECURE PUBLIC CANCELLATION
# -------------------------

@public_bp.patch("/booking/<string:booking_token>/cancel")
def cancel_public_booking(booking_token):

    appointment = db.session.scalar(
        db.select(Appointment).where(
            Appointment.booking_token == booking_token
        )
    )

    if appointment is None:
        return jsonify({
            "error": "Booking not found."
        }), 404

    if appointment.status == "cancelled":
        return jsonify({
            "message": "Appointment is already cancelled."
        }), 200

    if appointment.status == "completed":
        return jsonify({
            "error": "Completed appointments cannot be cancelled."
        }), 409

    appointment.status = "cancelled"

    try:
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to cancel appointment."
        }), 500

        # Send cancellation confirmation email
    email_html = cancellation_confirmation_email(
        customer_name=appointment.client.name,
        business_name=appointment.owner.business_name or appointment.owner.name,
        service_name=appointment.service.name,
        start_time=format_datetime(appointment.start_time)
    )

    send_email(
        to_email=appointment.client.email,
        subject=f"Appointment Cancelled - {appointment.service.name}",
        html_content=email_html
    )

    return jsonify({
        "message": "Appointment cancelled successfully.",
        "appointment": {
            "id": appointment.id,
            "status": appointment.status
        }
    }), 200