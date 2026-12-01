from decimal import Decimal, InvalidOperation

from flask import Blueprint, request, jsonify, session
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import Service
from app.security.auth import login_required


services_bp = Blueprint(
    "services",
    __name__,
    url_prefix="/api/services"
)


@services_bp.get("/")
@login_required
def get_services():

    services = db.session.scalars(
        db.select(Service)
        .where(Service.owner_id == session["user_id"])
        .order_by(Service.id.desc())
    ).all()

    return jsonify({
        "services": [
            {
                "id": service.id,
                "name": service.name,
                "description": service.description,
                "duration_minutes": service.duration_minutes,
                "price": str(service.price),
                "currency": service.currency,
                "is_active": service.is_active
            }
            for service in services
        ]
    }), 200


@services_bp.post("/")
@login_required
def create_service():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Request body must be valid JSON."
        }), 400

    name = data.get("name")
    description = data.get("description")
    duration_minutes = data.get("duration_minutes")
    price = data.get("price")
    currency = data.get("currency", "INR")

    # Validate required fields
    if not isinstance(name, str) or not name.strip():
        return jsonify({
            "error": "Service name is required."
        }), 400

    name = name.strip()

    if len(name) > 150:
        return jsonify({
            "error": "Service name must not exceed 150 characters."
        }), 400

    # Validate description
    if description is not None:
        if not isinstance(description, str):
            return jsonify({
                "error": "Description must be a string."
            }), 400

    if description and len(description) > 5000:
        return jsonify({
            "error": "Description must not exceed 5000 characters."
        }), 400

    # Validate duration
    if (
        isinstance(duration_minutes, bool)
        or not isinstance(duration_minutes, int)
        or duration_minutes <= 0
    ):
        return jsonify({
            "error": "Duration must be a positive integer."
        }), 400

    # Validate price
    if isinstance(price, bool) or price is None:
        return jsonify({
            "error": "Price must be a valid non-negative number."
        }), 400

    try:
        price = Decimal(str(price))

        if not price.is_finite() or price < 0:
            raise InvalidOperation

        if price.as_tuple().exponent < -2:
            raise InvalidOperation

        if price >= Decimal("100000000"):
            raise InvalidOperation

    except (InvalidOperation, ValueError, TypeError):
        return jsonify({
            "error": "Price must be a valid non-negative number with at most 2 decimal places."
        }), 400

    # Validate currency
    if (
        not isinstance(currency, str)
        or len(currency) != 3
        or not currency.isalpha()
    ):
        return jsonify({
            "error": "Currency must be a 3-letter code."
        }), 400

    currency = currency.upper()

    # Create service
    service = Service(
        owner_id=session["user_id"],
        name=name,
        description=description,
        duration_minutes=duration_minutes,
        price=price,
        currency=currency
    )

    try:
        db.session.add(service)
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to create service."
        }), 500

    return jsonify({
        "message": "Service created successfully.",
        "service": {
            "id": service.id,
            "owner_id": service.owner_id,
            "name": service.name,
            "description": service.description,
            "duration_minutes": service.duration_minutes,
            "price": str(service.price),
            "currency": service.currency,
            "is_active": service.is_active
        }
    }), 201

@services_bp.patch("/<int:service_id>")
@login_required
def update_service(service_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({
            "error": "Request body must contain valid JSON data."
        }), 400

    # Find the service belonging to the logged-in owner
    service = db.session.scalar(
        db.select(Service).where(
            Service.id == service_id,
            Service.owner_id == session["user_id"]
        )
    )

    if service is None:
        return jsonify({
            "error": "Service not found."
        }), 404

    # Validate and update name
    if "name" in data:

        name = data["name"]

        if not isinstance(name, str) or not name.strip():
            return jsonify({
                "error": "Service name must be a non-empty string."
            }), 400

        name = name.strip()

        if len(name) > 150:
            return jsonify({
                "error": "Service name must not exceed 150 characters."
            }), 400

        service.name = name

    # Validate and update description
    if "description" in data:

        description = data["description"]

        if description is not None and not isinstance(description, str):
            return jsonify({
                "error": "Description must be a string."
            }), 400

        if description and len(description) > 5000:
            return jsonify({
                "error": "Description must not exceed 5000 characters."
            }), 400

        service.description = description

    # Validate and update duration
    if "duration_minutes" in data:

        duration = data["duration_minutes"]

        if (
            isinstance(duration, bool)
            or not isinstance(duration, int)
            or duration <= 0
        ):
            return jsonify({
                "error": "Duration must be a positive integer."
            }), 400

        service.duration_minutes = duration

    # Validate and update price
    if "price" in data:

        price = data["price"]

        if isinstance(price, bool) or price is None:
            return jsonify({
                "error": "Price must be a valid non-negative number."
            }), 400

        try:
            price = Decimal(str(price))

            if not price.is_finite() or price < 0:
                raise InvalidOperation

            if price.as_tuple().exponent < -2:
                raise InvalidOperation

            if price >= Decimal("100000000"):
                raise InvalidOperation

        except (InvalidOperation, ValueError, TypeError):
            return jsonify({
                "error": "Price must be a valid non-negative number with at most 2 decimal places."
            }), 400

        service.price = price

    # Validate and update currency
    if "currency" in data:

        currency = data["currency"]

        if (
            not isinstance(currency, str)
            or len(currency) != 3
            or not currency.isalpha()
        ):
            return jsonify({
                "error": "Currency must be a 3-letter code."
            }), 400

        service.currency = currency.upper()

    try:
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to update service."
        }), 500

    return jsonify({
        "message": "Service updated successfully.",
        "service": {
            "id": service.id,
            "owner_id": service.owner_id,
            "name": service.name,
            "description": service.description,
            "duration_minutes": service.duration_minutes,
            "price": str(service.price),
            "currency": service.currency,
            "is_active": service.is_active
        }
    }), 200

@services_bp.delete("/<int:service_id>")
@login_required
def deactivate_service(service_id):

    service = db.session.scalar(
        db.select(Service).where(
            Service.id == service_id,
            Service.owner_id == session["user_id"]
        )
    )

    if service is None:
        return jsonify({
            "error": "Service not found."
        }), 404

    if not service.is_active:
        return jsonify({
            "message": "Service is already inactive."
        }), 200

    service.is_active = False

    try:
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to deactivate service."
        }), 500

    return jsonify({
        "message": "Service deactivated successfully.",
        "service": {
            "id": service.id,
            "name": service.name,
            "is_active": service.is_active
        }
    }), 200