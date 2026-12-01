from flask import Blueprint, jsonify, request, session
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import Client, Appointment
from app.security.auth import login_required


clients_bp = Blueprint(
    "clients",
    __name__,
    url_prefix="/api/clients"
)


# Helper: Validate email format
def is_valid_email(email):

    if not isinstance(email, str):
        return False

    email = email.strip()

    return (
        len(email) <= 255
        and "@" in email
        and "." in email.split("@")[-1]
        and " " not in email
    )


# Helper: Format client response
def format_client(client):

    return {
        "id": client.id,
        "owner_id": client.owner_id,
        "name": client.name,
        "email": client.email,
        "phone": client.phone,
        "notes": client.notes,
        "created_at": client.created_at.isoformat()
    }


# GET: Retrieve all clients belonging to the logged-in owner
@clients_bp.get("/")
@login_required
def get_clients():

    clients = db.session.scalars(
        db.select(Client)
        .where(Client.owner_id == session["user_id"])
        .order_by(Client.name)
    ).all()

    return jsonify({
        "clients": [
            format_client(client)
            for client in clients
        ]
    }), 200


# POST: Create a new client
@clients_bp.post("/")
@login_required
def create_client():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Request body must be valid JSON."
        }), 400

    name = data.get("name")
    email = data.get("email")
    phone = data.get("phone")
    notes = data.get("notes")

    # Validate name
    if not isinstance(name, str) or not name.strip():
        return jsonify({
            "error": "Client name is required."
        }), 400

    name = name.strip()

    if len(name) > 120:
        return jsonify({
            "error": "Client name must not exceed 120 characters."
        }), 400

    # Validate email
    if not is_valid_email(email):
        return jsonify({
            "error": "A valid email address is required."
        }), 400

    email = email.strip().lower()

    # Validate phone
    if phone is not None:

        if not isinstance(phone, str):
            return jsonify({
                "error": "Phone must be a string."
            }), 400

        phone = phone.strip()

        if len(phone) > 30:
            return jsonify({
                "error": "Phone must not exceed 30 characters."
            }), 400

    # Validate notes
    if notes is not None:

        if not isinstance(notes, str):
            return jsonify({
                "error": "Notes must be a string."
            }), 400

    # Prevent duplicate email for the same owner
    existing_client = db.session.scalar(
        db.select(Client).where(
            Client.owner_id == session["user_id"],
            Client.email == email
        )
    )

    if existing_client is not None:
        return jsonify({
            "error": "A client with this email already exists."
        }), 409

    # Create client
    client = Client(
        owner_id=session["user_id"],
        name=name,
        email=email,
        phone=phone,
        notes=notes
    )

    try:
        db.session.add(client)
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to create client."
        }), 500

    return jsonify({
        "message": "Client created successfully.",
        "client": format_client(client)
    }), 201


# PATCH: Update an existing client
@clients_bp.patch("/<int:client_id>")
@login_required
def update_client(client_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({
            "error": "Request body must contain valid JSON data."
        }), 400

    # Find client belonging to logged-in owner
    client = db.session.scalar(
        db.select(Client).where(
            Client.id == client_id,
            Client.owner_id == session["user_id"]
        )
    )

    if client is None:
        return jsonify({
            "error": "Client not found."
        }), 404

    # Validate name if provided
    if "name" in data:

        name = data["name"]

        if not isinstance(name, str) or not name.strip():
            return jsonify({
                "error": "Client name must be a non-empty string."
            }), 400

        name = name.strip()

        if len(name) > 120:
            return jsonify({
                "error": "Client name must not exceed 120 characters."
            }), 400

        client.name = name

    # Validate email if provided
    if "email" in data:

        email = data["email"]

        if not is_valid_email(email):
            return jsonify({
                "error": "A valid email address is required."
            }), 400

        email = email.strip().lower()

        # Check for duplicate email excluding current client
        existing_client = db.session.scalar(
            db.select(Client).where(
                Client.owner_id == session["user_id"],
                Client.email == email,
                Client.id != client_id
            )
        )

        if existing_client is not None:
            return jsonify({
                "error": "A client with this email already exists."
            }), 409

        client.email = email

    # Validate phone if provided
    if "phone" in data:

        phone = data["phone"]

        if phone is not None:

            if not isinstance(phone, str):
                return jsonify({
                    "error": "Phone must be a string."
                }), 400

            phone = phone.strip()

            if len(phone) > 30:
                return jsonify({
                    "error": "Phone must not exceed 30 characters."
                }), 400

        client.phone = phone

    # Validate notes if provided
    if "notes" in data:

        notes = data["notes"]

        if notes is not None and not isinstance(notes, str):
            return jsonify({
                "error": "Notes must be a string."
            }), 400

        client.notes = notes

    try:
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to update client."
        }), 500

    return jsonify({
        "message": "Client updated successfully.",
        "client": format_client(client)
    }), 200


# DELETE: Delete a client
@clients_bp.delete("/<int:client_id>")
@login_required
def delete_client(client_id):

    # Find client belonging to logged-in owner
    client = db.session.scalar(
        db.select(Client).where(
            Client.id == client_id,
            Client.owner_id == session["user_id"]
        )
    )

    if client is None:
        return jsonify({
            "error": "Client not found."
        }), 404

    # Prevent deletion if the client has appointments
    existing_appointments = db.session.scalar(
        db.select(Appointment.id).where(
            Appointment.client_id == client_id,
            Appointment.owner_id == session["user_id"]
        ).limit(1)
    )

    if existing_appointments is not None:
        return jsonify({
            "error": "This client has appointments and cannot be deleted."
        }), 409

    try:
        db.session.delete(client)
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "error": "Unable to delete client."
        }), 500

    return jsonify({
        "message": "Client deleted successfully."
    }), 200