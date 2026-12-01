from datetime import datetime, timedelta, timezone
from uuid import uuid4
from unittest.mock import patch

from app import create_app
from app.extensions import db
from app.models import User, Service, Client, Appointment


app = create_app()
client = app.test_client()

OWNER_ID = 1
TEST_EMAIL = f"phase8_{uuid4().hex[:8]}@appointly.com"

passed = 0
failed = 0
created_appointment_id = None
created_client_id = None


def test(name, response_status, expected_status):
    global passed, failed

    if response_status == expected_status:
        print(f"PASS: {name} ({response_status})")
        passed += 1
    else:
        print(
            f"FAIL: {name} | Expected {expected_status}, "
            f"got {response_status}"
        )
        failed += 1


try:

    # ------------------------------------------------
    # FIND OWNER, SERVICE AND AVAILABLE SLOT
    # ------------------------------------------------

    with app.app_context():

        owner = db.session.get(User, OWNER_ID)

        if owner is None or not owner.is_active:
            raise RuntimeError("Test business not found.")

        service = db.session.scalar(
            db.select(Service).where(
                Service.owner_id == OWNER_ID,
                Service.is_active == True
            ).order_by(Service.id)
        )

        if service is None:
            raise RuntimeError("No active service found.")

        service_id = service.id

    valid_slot = None

    future_date = datetime.now(timezone.utc).date()

    for _ in range(60):

        future_date += timedelta(days=1)

        date_string = future_date.isoformat()

        response = client.get(
            f"/api/public/business/{OWNER_ID}/slots"
            f"?service_id={service_id}&date={date_string}"
        )

        if response.status_code == 200:

            slots = response.get_json().get("slots", [])

            if slots:
                valid_slot = slots[0]
                break

    if valid_slot is None:
        raise RuntimeError("No available slot found within 60 days.")

    print("\nSelected integration test slot:", valid_slot)

    # ------------------------------------------------
    # TEST BOOKING EMAIL INTEGRATION
    # ------------------------------------------------

    booking_data = {
        "name": "Phase 8 Integration Customer",
        "email": TEST_EMAIL,
        "phone": "9876543210",
        "service_id": service_id,
        "start_time": valid_slot,
        "notes": "Phase 8 integration test"
    }

    with patch("app.routes.public.send_email") as mock_email:

        response = client.post(
            f"/api/public/business/{OWNER_ID}/book",
            json=booking_data
        )

        test(
            "Public booking succeeds",
            response.status_code,
            201
        )

        test(
            "Booking confirmation email triggered",
            mock_email.call_count,
            1
        )

        if response.status_code == 201:

            created_appointment_id = (
                response.get_json()["appointment"]["id"]
            )

            with app.app_context():

                appointment = db.session.get(
                    Appointment,
                    created_appointment_id
                )

                if appointment is not None:

                    test_token = appointment.booking_token

                    test(
                        "Booking has secure token",
                        bool(test_token),
                        True
                    )

                    test_client_record = db.session.scalar(
                        db.select(Client).where(
                            Client.owner_id == OWNER_ID,
                            Client.email == TEST_EMAIL
                        )
                    )

                    if test_client_record:
                        created_client_id = test_client_record.id

                else:
                    test_token = None

    # ------------------------------------------------
    # TEST CANCELLATION EMAIL INTEGRATION
    # ------------------------------------------------

    if created_appointment_id and test_token:

        with patch("app.routes.public.send_email") as mock_email:

            response = client.patch(
                f"/api/public/booking/{test_token}/cancel"
            )

            test(
                "Public cancellation succeeds",
                response.status_code,
                200
            )

            test(
                "Cancellation confirmation email triggered",
                mock_email.call_count,
                1
            )

    else:

        print("Skipping cancellation integration tests.")
        failed += 2

finally:

    # ------------------------------------------------
    # CLEANUP ONLY OUR TEMPORARY RECORDS
    # ------------------------------------------------

    with app.app_context():

        if created_appointment_id:

            appointment = db.session.get(
                Appointment,
                created_appointment_id
            )

            if appointment:
                db.session.delete(appointment)

        if created_client_id:

            client_record = db.session.get(
                Client,
                created_client_id
            )

            if client_record:
                db.session.delete(client_record)

        db.session.commit()

    print("\nTemporary integration test records cleaned up.")


# ------------------------------------------------
# RESULTS
# ------------------------------------------------

print("\n===================================")
print("PHASE 8 INTEGRATION TEST RESULTS")
print("===================================")
print("Passed:", passed)
print("Failed:", failed)
print("===================================")
