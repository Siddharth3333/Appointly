from app import create_app
from app.extensions import db
from app.models import Appointment, User, Client, Service
from datetime import datetime, timezone, timedelta

app = create_app()
client = app.test_client()

passed = 0
failed = 0


def test(name, response, expected_status):
    global passed, failed

    if response.status_code == expected_status:
        print(f"PASS: {name} ({response.status_code})")
        passed += 1
    else:
        print(f"FAIL: {name} | Expected {expected_status}, got {response.status_code}")
        print(response.get_json())
        failed += 1


# ------------------------------------------------
# SETUP
# ------------------------------------------------

with app.app_context():

    owner = db.session.scalar(
        db.select(User).order_by(User.id)
    )

    if owner is None:
        print("No owner found. Tests cannot continue.")
        raise SystemExit(1)

    owner_id = owner.id

    service = db.session.scalar(
        db.select(Service).where(
            Service.owner_id == owner_id,
            Service.is_active == True
        )
    )

    if service is None:
        print("No active service found. Tests cannot continue.")
        raise SystemExit(1)

    service_id = service.id
    service_duration = service.duration_minutes

    client_record = db.session.scalar(
        db.select(Client).where(
            Client.owner_id == owner_id
        )
    )

    if client_record is None:
        print("No client found. Tests cannot continue.")
        raise SystemExit(1)

    client_id = client_record.id

    future_time = datetime.now(timezone.utc) + timedelta(days=30)

    future_time = future_time.replace(
        tzinfo=None,
        minute=0,
        second=0,
        microsecond=0
    )

    test_appointment = Appointment(
        owner_id=owner_id,
        client_id=client_id,
        service_id=service_id,
        start_time=future_time,
        end_time=future_time + timedelta(minutes=service_duration),
        status="confirmed",
        notes="Phase 7 test appointment"
    )

    db.session.add(test_appointment)
    db.session.commit()

    test_appointment_id = test_appointment.id
    test_token = test_appointment.booking_token

    print("\n--- Phase 7 Test Setup ---")
    print("Owner ID:", owner_id)
    print("Service ID:", service_id)
    print("Client ID:", client_id)
    print("Temporary Appointment ID:", test_appointment_id)


# Simulate authenticated owner session

with client.session_transaction() as sess:
    sess["user_id"] = owner_id

print("\n--- Authenticated Test Session Created ---")


# ------------------------------------------------
# APPOINTMENT FILTERING
# ------------------------------------------------

response = client.get("/api/appointments/")
test("Retrieve appointments", response, 200)

response = client.get("/api/appointments/?status=confirmed")
test("Filter confirmed appointments", response, 200)

response = client.get("/api/appointments/?status=cancelled")
test("Filter cancelled appointments", response, 200)

response = client.get("/api/appointments/?status=completed")
test("Filter completed appointments", response, 200)

response = client.get("/api/appointments/?status=invalid")
test("Reject invalid status", response, 400)

response = client.get(f"/api/appointments/?service_id={service_id}")
test("Filter by service", response, 200)

response = client.get("/api/appointments/?service_id=invalid")
test("Reject invalid service filter", response, 400)

response = client.get("/api/appointments/?date=invalid")
test("Reject invalid date filter", response, 400)


# ------------------------------------------------
# PUBLIC BOOKING LOOKUP
# ------------------------------------------------

response = client.get(f"/api/public/booking/{test_token}")
test("Public booking lookup", response, 200)

response = client.get("/api/public/booking/invalid-token")
test("Reject invalid booking token", response, 404)


# ------------------------------------------------
# PUBLIC CANCELLATION
# ------------------------------------------------

response = client.patch(
    f"/api/public/booking/{test_token}/cancel"
)
test("Public booking cancellation", response, 200)

response = client.patch(
    f"/api/public/booking/{test_token}/cancel"
)
test("Repeated cancellation", response, 200)


# ------------------------------------------------
# APPOINTMENT COMPLETION
# ------------------------------------------------

with app.app_context():

    completion_start = future_time + timedelta(days=1)

    completion_appointment = Appointment(
        owner_id=owner_id,
        client_id=client_id,
        service_id=service_id,
        start_time=completion_start,
        end_time=completion_start + timedelta(minutes=service_duration),
        status="confirmed",
        notes="Completion test"
    )

    db.session.add(completion_appointment)
    db.session.commit()

    completion_id = completion_appointment.id


response = client.patch(
    f"/api/appointments/{completion_id}/complete"
)
test("Mark appointment completed", response, 200)

response = client.patch(
    f"/api/appointments/{completion_id}/complete"
)
test("Repeated completion", response, 200)


# ------------------------------------------------
# CLEANUP
# ------------------------------------------------

with app.app_context():

    temporary_appointment = db.session.get(
        Appointment, test_appointment_id
    )

    completion_record = db.session.get(
        Appointment, completion_id
    )

    if temporary_appointment is not None:
        db.session.delete(temporary_appointment)

    if completion_record is not None:
        db.session.delete(completion_record)

    db.session.commit()

print("\n--- Temporary Test Records Cleaned Up ---")


# ------------------------------------------------
# RESULTS
# ------------------------------------------------

print("\n===================================")
print("PHASE 7 TEST RESULTS")
print("===================================")
print("Passed:", passed)
print("Failed:", failed)
print("===================================")
