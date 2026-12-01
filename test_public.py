
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app import create_app
from app.extensions import db
from app.models import User, Service, Client, Appointment


app = create_app()
client = app.test_client()

OWNER_ID = 1
TEST_EMAIL = f"public_test_{uuid4().hex[:8]}@appointly.com"

created_appointment_id = None
created_client_id = None

passed = 0
failed = 0


def check(name, actual, expected):
    global passed, failed

    if actual == expected:
        passed += 1
        print(f"PASS: {name} | Status: {actual}")
    else:
        failed += 1
        print(
            f"FAIL: {name} | "
            f"Expected: {expected} | Actual: {actual}"
        )


def run_tests():

    global created_appointment_id, created_client_id

    with app.app_context():

        owner = db.session.get(User, OWNER_ID)

        if owner is None or not owner.is_active:
            print("ERROR: Test business (owner ID 1) not found.")
            return

        active_service = db.session.scalar(
            db.select(Service).where(
                Service.owner_id == OWNER_ID,
                Service.is_active == True
            ).order_by(Service.id)
        )

        if active_service is None:
            print("ERROR: No active service found for owner ID 1.")
            return

        service_id = active_service.id

        print("\n========== PUBLIC API TESTS ==========\n")

        # Test 1: Public business profile
        response = client.get(
            f"/api/public/business/{OWNER_ID}"
        )

        check(
            "Public business profile",
            response.status_code,
            200
        )

        # Test 2: Invalid business
        response = client.get(
            "/api/public/business/99999"
        )

        check(
            "Invalid business",
            response.status_code,
            404
        )

        # Test 3: Public services
        response = client.get(
            f"/api/public/business/{OWNER_ID}/services"
        )

        check(
            "Public service listing",
            response.status_code,
            200
        )

        # Test 4: Invalid business services
        response = client.get(
            "/api/public/business/99999/services"
        )

        check(
            "Services for invalid business",
            response.status_code,
            404
        )

        # Test 5: Missing slot parameters
        response = client.get(
            f"/api/public/business/{OWNER_ID}/slots"
        )

        check(
            "Missing slot parameters",
            response.status_code,
            400
        )

        # Test 6: Invalid service ID
        response = client.get(
            f"/api/public/business/{OWNER_ID}/slots"
            "?service_id=abc&date=2027-01-01"
        )

        check(
            "Invalid service ID in slot query",
            response.status_code,
            400
        )

        # Test 7: Invalid date
        response = client.get(
            f"/api/public/business/{OWNER_ID}/slots"
            f"?service_id={service_id}&date=invalid"
        )

        check(
            "Invalid date in slot query",
            response.status_code,
            400
        )

        # Test 8: Nonexistent service
        response = client.get(
            f"/api/public/business/{OWNER_ID}/slots"
            "?service_id=99999&date=2027-01-04"
        )

        check(
            "Nonexistent service",
            response.status_code,
            404
        )

        # Find a future Monday with available slots
        future_date = (
            datetime.now(timezone.utc).date()
        )

        valid_date = None
        available_slots = []

        for _ in range(30):

            future_date += timedelta(days=1)

            if future_date.weekday() != 0:
                continue

            date_string = future_date.isoformat()

            response = client.get(
                f"/api/public/business/{OWNER_ID}/slots"
                f"?service_id={service_id}&date={date_string}"
            )

            if response.status_code == 200:

                slots = response.get_json()["slots"]

                if slots:
                    valid_date = date_string
                    available_slots = slots
                    break

        if valid_date is None:
            print(
                "ERROR: No available slots found "
                "on a future Monday within 30 days."
            )
            return

        # Test 9: Available slot retrieval
        check(
            "Available slots retrieval",
            response.status_code,
            200
        )

        print(
            f"Selected date: {valid_date}"
        )

        print(
            f"Available slots found: {len(available_slots)}"
        )

        # Select the first available slot
        selected_slot = available_slots[0]

        print(
            f"Selected slot: {selected_slot}"
        )

        # Test 10: Public booking without login
        booking_data = {
            "name": "Public Test Customer",
            "email": TEST_EMAIL,
            "phone": "9876543210",
            "service_id": service_id,
            "start_time": selected_slot,
            "notes": "Public API test"
        }

        response = client.post(
            f"/api/public/business/{OWNER_ID}/book",
            json=booking_data
        )

        check(
            "Public booking without login",
            response.status_code,
            201
        )

        if response.status_code == 201:

            appointment_data = response.get_json()["appointment"]

            created_appointment_id = appointment_data["id"]

            print(
                "Created appointment ID:",
                created_appointment_id
            )

            with app.app_context():

                test_client_record = db.session.scalar(
                    db.select(Client).where(
                        Client.owner_id == OWNER_ID,
                        Client.email == TEST_EMAIL
                    )
                )

                if test_client_record:
                    created_client_id = test_client_record.id

        # Test 11: Duplicate booking
        response = client.post(
            f"/api/public/business/{OWNER_ID}/book",
            json=booking_data
        )

        check(
            "Duplicate booking conflict",
            response.status_code,
            409
        )

        # Test 12: Missing booking fields
        response = client.post(
            f"/api/public/business/{OWNER_ID}/book",
            json={}
        )

        check(
            "Missing booking fields",
            response.status_code,
            400
        )

        # Test 13: Invalid customer name
        response = client.post(
            f"/api/public/business/{OWNER_ID}/book",
            json={
                **booking_data,
                "name": ""
            }
        )

        check(
            "Invalid customer name",
            response.status_code,
            400
        )

        # Test 14: Invalid email
        response = client.post(
            f"/api/public/business/{OWNER_ID}/book",
            json={
                **booking_data,
                "email": "invalid-email"
            }
        )

        check(
            "Invalid customer email",
            response.status_code,
            400
        )

        # Test 15: Invalid phone
        response = client.post(
            f"/api/public/business/{OWNER_ID}/book",
            json={
                **booking_data,
                "phone": 123456
            }
        )

        check(
            "Invalid customer phone",
            response.status_code,
            400
        )

        # Test 16: Invalid service ID
        response = client.post(
            f"/api/public/business/{OWNER_ID}/book",
            json={
                **booking_data,
                "service_id": "invalid"
            }
        )

        check(
            "Invalid booking service ID",
            response.status_code,
            400
        )

        # Test 17: Invalid timestamp
        response = client.post(
            f"/api/public/business/{OWNER_ID}/book",
            json={
                **booking_data,
                "start_time": "invalid"
            }
        )

        check(
            "Invalid booking timestamp",
            response.status_code,
            400
        )

        # Test 18: Timestamp without timezone
        response = client.post(
            f"/api/public/business/{OWNER_ID}/book",
            json={
                **booking_data,
                "start_time": "2027-01-04T09:00:00"
            }
        )

        check(
            "Timestamp without timezone",
            response.status_code,
            400
        )

        # Test 19: Past appointment
        past_booking = {
            **booking_data,
            "start_time": "2020-01-06T09:00:00Z"
        }

        response = client.post(
            f"/api/public/business/{OWNER_ID}/book",
            json=past_booking
        )

        check(
            "Booking in the past",
            response.status_code,
            409
        )

        # Test 20: Invalid notes
        response = client.post(
            f"/api/public/business/{OWNER_ID}/book",
            json={
                **booking_data,
                "notes": 123
            }
        )

        check(
            "Invalid booking notes",
            response.status_code,
            400
        )

        print("\n========== CLEANUP ==========\n")

        # Remove test appointment and client
        with app.app_context():

            if created_appointment_id:

                appointment = db.session.get(
                    Appointment,
                    created_appointment_id
                )

                if appointment:
                    db.session.delete(appointment)

            if created_client_id:

                test_client_record = db.session.get(
                    Client,
                    created_client_id
                )

                if test_client_record:
                    db.session.delete(test_client_record)

            db.session.commit()

        print("Test booking and client cleaned up.")


run_tests()

print("\n========== TEST SUMMARY ==========\n")
print(f"Passed: {passed}")
print(f"Failed: {failed}")
print(f"Total: {passed + failed}")
