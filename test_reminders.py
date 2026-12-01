from app import create_app

app = create_app()
client = app.test_client()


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

    response = client.get("/api/reminders/")
    test("Unauthenticated reminder retrieval", response, 401)

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "test_1996dbca@appointly.com",
            "password": "AppointlyTest123!"
        }
    )

    test("Login", login_response, 200)


    # --------------------------------------------------
    # TEST 2: INITIAL REMINDER RETRIEVAL
    # --------------------------------------------------

    response = client.get("/api/reminders/")
    test("Initial reminder retrieval", response, 200)


    # --------------------------------------------------
    # TEST 3: INVALID REMINDER CREATION
    # --------------------------------------------------

    response = client.post(
        "/api/reminders/",
        json={}
    )

    test("Missing reminder fields", response, 400)


    response = client.post(
        "/api/reminders/",
        json={
            "appointment_id": "invalid",
            "reminder_type": "email",
            "scheduled_at": "2027-01-04T03:45:00Z"
        }
    )

    test("Invalid appointment ID type", response, 400)


    response = client.post(
        "/api/reminders/",
        json={
            "appointment_id": 2,
            "reminder_type": "invalid",
            "scheduled_at": "2027-01-04T03:45:00Z"
        }
    )

    test("Invalid reminder type", response, 400)


    response = client.post(
        "/api/reminders/",
        json={
            "appointment_id": 2,
            "reminder_type": "email",
            "scheduled_at": "invalid timestamp"
        }
    )

    test("Invalid scheduled timestamp", response, 400)


    response = client.post(
        "/api/reminders/",
        json={
            "appointment_id": 2,
            "reminder_type": "email",
            "scheduled_at": "2027-01-04T03:45:00"
        }
    )

    test("Timestamp without timezone", response, 400)


    response = client.post(
        "/api/reminders/",
        json={
            "appointment_id": 2,
            "reminder_type": "email",
            "scheduled_at": "2027-01-04T05:00:00Z"
        }
    )

    test("Reminder scheduled after appointment", response, 400)


    response = client.post(
        "/api/reminders/",
        json={
            "appointment_id": 99999,
            "reminder_type": "email",
            "scheduled_at": "2027-01-04T03:45:00Z"
        }
    )

    test("Nonexistent appointment", response, 404)


    # --------------------------------------------------
    # TEST 4: REMINDER FOR CANCELLED APPOINTMENT
    # --------------------------------------------------

    response = client.post(
        "/api/reminders/",
        json={
            "appointment_id": 1,
            "reminder_type": "email",
            "scheduled_at": "2027-01-04T02:00:00Z"
        }
    )

    test("Reminder for cancelled appointment", response, 409)


    # --------------------------------------------------
    # TEST 5: CREATE VALID REMINDER
    # --------------------------------------------------

    reminder_response = client.post(
        "/api/reminders/",
        json={
            "appointment_id": 2,
            "reminder_type": "email",
            "scheduled_at": "2027-01-04T03:45:00Z"
        }
    )

    test("Create valid reminder", reminder_response, 201)

    reminder_id = None

    if reminder_response.status_code == 201:
        reminder_id = reminder_response.get_json()["reminder"]["id"]
        print("Reminder ID:", reminder_id)


    # --------------------------------------------------
    # TEST 6: RETRIEVE SPECIFIC REMINDER
    # --------------------------------------------------

    if reminder_id is not None:

        response = client.get(
            f"/api/reminders/{reminder_id}"
        )

        test("Retrieve specific reminder", response, 200)


    response = client.get(
        "/api/reminders/99999"
    )

    test("Retrieve nonexistent reminder", response, 404)


    # --------------------------------------------------
    # TEST 7: UPDATE REMINDER
    # --------------------------------------------------

    if reminder_id is not None:

        response = client.patch(
            f"/api/reminders/{reminder_id}",
            json={
                "reminder_type": "whatsapp",
                "scheduled_at": "2027-01-04T03:30:00Z"
            }
        )

        test("Update reminder type and schedule", response, 200)


        response = client.patch(
            f"/api/reminders/{reminder_id}",
            json={
                "reminder_type": "invalid"
            }
        )

        test("Invalid reminder type update", response, 400)


        response = client.patch(
            f"/api/reminders/{reminder_id}",
            json={
                "scheduled_at": "invalid"
            }
        )

        test("Invalid schedule update", response, 400)


        response = client.patch(
            f"/api/reminders/{reminder_id}",
            json={
                "scheduled_at": "2027-01-04T05:00:00Z"
            }
        )

        test("Schedule after appointment update", response, 400)


        response = client.patch(
            f"/api/reminders/{reminder_id}",
            json={}
        )

        test("Empty reminder update", response, 400)


    # --------------------------------------------------
    # TEST 8: CREATE SECOND REMINDER
    # --------------------------------------------------

    second_reminder_response = client.post(
        "/api/reminders/",
        json={
            "appointment_id": 2,
            "reminder_type": "sms",
            "scheduled_at": "2027-01-04T03:15:00Z"
        }
    )

    test("Create second reminder", second_reminder_response, 201)

    second_reminder_id = None

    if second_reminder_response.status_code == 201:
        second_reminder_id = second_reminder_response.get_json()["reminder"]["id"]
        print("Second Reminder ID:", second_reminder_id)


    # --------------------------------------------------
    # TEST 9: MARK REMINDER AS SENT
    # --------------------------------------------------

    if reminder_id is not None:

        response = client.patch(
            f"/api/reminders/{reminder_id}/mark-sent"
        )

        test("Mark reminder as sent", response, 200)


        response = client.patch(
            f"/api/reminders/{reminder_id}/mark-sent"
        )

        test("Mark already sent reminder", response, 200)


        response = client.patch(
            f"/api/reminders/{reminder_id}",
            json={
                "reminder_type": "sms"
            }
        )

        test("Update sent reminder", response, 409)


    # --------------------------------------------------
    # TEST 10: DELETE REMINDER
    # --------------------------------------------------

    if second_reminder_id is not None:

        response = client.delete(
            f"/api/reminders/{second_reminder_id}"
        )

        test("Delete second reminder", response, 200)


        response = client.delete(
            f"/api/reminders/{second_reminder_id}"
        )

        test("Delete nonexistent reminder after deletion", response, 404)


    # --------------------------------------------------
    # TEST 11: DELETE SENT REMINDER
    # --------------------------------------------------

    if reminder_id is not None:

        response = client.delete(
            f"/api/reminders/{reminder_id}"
        )

        test("Delete sent reminder", response, 200)


    # --------------------------------------------------
    # TEST 12: FINAL RETRIEVAL
    # --------------------------------------------------

    response = client.get("/api/reminders/")
    test("Final reminder retrieval", response, 200)


    # --------------------------------------------------
    # TEST 13: LOGOUT
    # --------------------------------------------------

    response = client.post("/api/auth/logout")
    test("Logout", response, 200)


    response = client.get("/api/reminders/")
    test("Reminder access after logout", response, 401)


    print("\n--- REMINDER TESTING COMPLETED ---")