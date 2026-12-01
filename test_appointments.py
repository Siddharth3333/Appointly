from app import create_app
from app.extensions import db

app = create_app()
client = app.test_client()

BASE = "/api"

def test(name, response, expected):
    status = response.status_code
    result = "PASS" if status == expected else "FAIL"

    print(f"{result} | {name} | Expected: {expected}, Received: {status}")

    if status != expected:
        print("Response:", response.get_json())


with app.app_context():

    # --------------------------------------------------
    # TEST 1: AUTHENTICATION
    # --------------------------------------------------

    response = client.get("/api/appointments/")
    test("Unauthenticated appointment retrieval", response, 401)

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "test_1996dbca@appointly.com",
            "password": "AppointlyTest123!"
        }
    )

    test("Login", login_response, 200)


    # --------------------------------------------------
    # TEST 2: CREATE TEST CLIENT
    # --------------------------------------------------

    client_response = client.post(
        "/api/clients/",
        json={
            "name": "Appointment Test Client",
            "email": "appointment_test_client@app.com",
            "phone": "9876543210",
            "notes": "Created for appointment testing"
        }
    )

    test("Create test client", client_response, 201)

    client_id = None

    if client_response.status_code == 201:
        client_id = client_response.get_json()["client"]["id"]
        print("Client ID:", client_id)


    # --------------------------------------------------
    # TEST 3: CREATE ACTIVE TEST SERVICE
    # --------------------------------------------------

    service_response = client.post(
        "/api/services/",
        json={
            "name": "Appointment Test Service",
            "description": "Created for appointment testing",
            "duration_minutes": 45,
            "price": 500,
            "currency": "INR"
        }
    )

    test("Create active test service", service_response, 201)

    service_id = None

    if service_response.status_code == 201:
        service_id = service_response.get_json()["service"]["id"]
        print("Service ID:", service_id)


    # --------------------------------------------------
    # TEST 4: INITIAL APPOINTMENT RETRIEVAL
    # --------------------------------------------------

    response = client.get("/api/appointments/")
    test("Retrieve appointments", response, 200)


    # --------------------------------------------------
    # TEST 5: INVALID BOOKING INPUTS
    # --------------------------------------------------

    response = client.post(
        "/api/appointments/",
        json={}
    )

    test("Missing booking fields", response, 400)


    response = client.post(
        "/api/appointments/",
        json={
            "client_id": "invalid",
            "service_id": service_id,
            "start_time": "2027-01-04T03:30:00Z"
        }
    )

    test("Invalid client ID type", response, 400)


    response = client.post(
        "/api/appointments/",
        json={
            "client_id": client_id,
            "service_id": "invalid",
            "start_time": "2027-01-04T03:30:00Z"
        }
    )

    test("Invalid service ID type", response, 400)


    response = client.post(
        "/api/appointments/",
        json={
            "client_id": client_id,
            "service_id": service_id,
            "start_time": "invalid timestamp"
        }
    )

    test("Invalid timestamp", response, 400)


    response = client.post(
        "/api/appointments/",
        json={
            "client_id": client_id,
            "service_id": service_id,
            "start_time": "2027-01-04T03:30:00"
        }
    )

    test("Timestamp without timezone", response, 400)


    # --------------------------------------------------
    # TEST 6: SUCCESSFUL BOOKING
    # --------------------------------------------------

    booking_response = client.post(
        "/api/appointments/",
        json={
            "client_id": client_id,
            "service_id": service_id,
            "start_time": "2027-01-04T03:30:00Z",
            "notes": "First test appointment"
        }
    )

    test("Book first appointment", booking_response, 201)

    appointment_id = None

    if booking_response.status_code == 201:
        appointment_id = booking_response.get_json()["appointment"]["id"]
        print("Appointment ID:", appointment_id)


    # --------------------------------------------------
    # TEST 7: APPOINTMENT CONFLICT
    # --------------------------------------------------

    response = client.post(
        "/api/appointments/",
        json={
            "client_id": client_id,
            "service_id": service_id,
            "start_time": "2027-01-04T04:00:00Z"
        }
    )

    test("Overlapping appointment booking", response, 409)


    # --------------------------------------------------
    # TEST 8: BOOK ANOTHER NON-CONFLICTING APPOINTMENT
    # --------------------------------------------------

    second_booking_response = client.post(
        "/api/appointments/",
        json={
            "client_id": client_id,
            "service_id": service_id,
            "start_time": "2027-01-04T04:30:00Z",
            "notes": "Second test appointment"
        }
    )

    test("Book second appointment", second_booking_response, 201)

    second_appointment_id = None

    if second_booking_response.status_code == 201:
        second_appointment_id = second_booking_response.get_json()["appointment"]["id"]
        print("Second Appointment ID:", second_appointment_id)


    # --------------------------------------------------
    # TEST 9: RETRIEVE SPECIFIC APPOINTMENT
    # --------------------------------------------------

    if appointment_id is not None:

        response = client.get(
            f"/api/appointments/{appointment_id}"
        )

        test("Retrieve specific appointment", response, 200)


        response = client.get(
            "/api/appointments/99999"
        )

        test("Retrieve nonexistent appointment", response, 404)


    # --------------------------------------------------
    # TEST 10: UPDATE APPOINTMENT NOTES
    # --------------------------------------------------

    if appointment_id is not None:

        response = client.patch(
            f"/api/appointments/{appointment_id}",
            json={
                "notes": "Updated appointment notes"
            }
        )

        test("Update appointment notes", response, 200)


    # --------------------------------------------------
    # TEST 11: RESCHEDULE TO CONFLICTING TIME
    # --------------------------------------------------

    if appointment_id is not None:

        response = client.patch(
            f"/api/appointments/{appointment_id}",
            json={
                "start_time": "2027-01-04T04:45:00Z"
            }
        )

        test("Reschedule into conflicting appointment", response, 409)


    # --------------------------------------------------
    # TEST 12: RESCHEDULE TO AVAILABLE TIME
    # --------------------------------------------------

    if appointment_id is not None:

        response = client.patch(
            f"/api/appointments/{appointment_id}",
            json={
                "start_time": "2027-01-04T03:00:00Z"
            }
        )

        test("Reschedule to available time", response, 200)


    # --------------------------------------------------
    # TEST 13: INVALID UPDATE
    # --------------------------------------------------

    if appointment_id is not None:

        response = client.patch(
            f"/api/appointments/{appointment_id}",
            json={
                "start_time": "invalid"
            }
        )

        test("Invalid reschedule timestamp", response, 400)


        response = client.patch(
            f"/api/appointments/{appointment_id}",
            json={
                "notes": 123
            }
        )

        test("Invalid notes type", response, 400)


    # --------------------------------------------------
    # TEST 14: BLOCKED TIME
    # --------------------------------------------------

    blocked_response = client.post(
        "/api/blocked-time/",
        json={
            "start_time": "2027-01-04T03:00:00Z",
            "end_time": "2027-01-04T03:45:00Z",
            "reason": "Appointment testing block"
        }
    )

    test("Create test blocked time", blocked_response, 201)

    blocked_id = None

    if blocked_response.status_code == 201:
        blocked_data = blocked_response.get_json()

        if "blocked_time" in blocked_data:
            blocked_id = blocked_data["blocked_time"]["id"]
        elif "block" in blocked_data:
            blocked_id = blocked_data["block"]["id"]


    # --------------------------------------------------
    # TEST 15: BOOKING DURING BLOCKED TIME
    # --------------------------------------------------

    response = client.post(
        "/api/appointments/",
        json={
            "client_id": client_id,
            "service_id": service_id,
            "start_time": "2027-01-04T03:00:00Z"
        }
    )

    test("Booking during blocked time", response, 409)


    # --------------------------------------------------
    # TEST 16: REMOVE TEST BLOCK
    # --------------------------------------------------

    if blocked_id is not None:

        response = client.delete(
            f"/api/blocked-time/{blocked_id}"
        )

        test("Delete test blocked time", response, 200)


    # --------------------------------------------------
    # TEST 17: CANCEL APPOINTMENT
    # --------------------------------------------------

    if appointment_id is not None:

        response = client.patch(
            f"/api/appointments/{appointment_id}/cancel"
        )

        test("Cancel appointment", response, 200)


        response = client.patch(
            f"/api/appointments/{appointment_id}/cancel"
        )

        test("Cancel already cancelled appointment", response, 200)


    # --------------------------------------------------
    # TEST 18: UPDATE CANCELLED APPOINTMENT
    # --------------------------------------------------

    if appointment_id is not None:

        response = client.patch(
            f"/api/appointments/{appointment_id}",
            json={
                "notes": "Attempt to update cancelled appointment"
            }
        )

        test("Update cancelled appointment", response, 409)


    # --------------------------------------------------
    # TEST 19: NONEXISTENT APPOINTMENT ACTIONS
    # --------------------------------------------------

    response = client.patch(
        "/api/appointments/99999/cancel"
    )

    test("Cancel nonexistent appointment", response, 404)


    response = client.patch(
        "/api/appointments/99999",
        json={
            "notes": "Test"
        }
    )

    test("Update nonexistent appointment", response, 404)


    # --------------------------------------------------
    # TEST 20: FINAL APPOINTMENT RETRIEVAL
    # --------------------------------------------------

    response = client.get("/api/appointments/")
    test("Final appointment retrieval", response, 200)


    # --------------------------------------------------
    # TEST 21: LOGOUT
    # --------------------------------------------------

    response = client.post("/api/auth/logout")
    test("Logout", response, 200)


    response = client.get("/api/appointments/")
    test("Appointment access after logout", response, 401)


    print("\n--- APPOINTMENT TESTING COMPLETED ---")