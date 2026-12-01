from app import create_app

app = create_app()

with app.test_client() as client:

    # Test 1: Unauthenticated access
    response = client.get("/api/blocked-time/")
    print("\n--- Unauthenticated Access ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 2: Login
    response = client.post(
        "/api/auth/login",
        json={
            "email": "test_1996dbca@appointly.com",
            "password": "AppointlyTest123!"
        }
    )
    print("\n--- Login ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 3: Initial retrieval
    response = client.get("/api/blocked-time/")
    print("\n--- Initial Blocked Time Retrieval ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 4: Create first blocked period
    response = client.post(
        "/api/blocked-time/",
        json={
            "start_time": "2027-01-10T09:00:00+05:30",
            "end_time": "2027-01-10T11:00:00+05:30",
            "reason": "Personal appointment"
        }
    )
    print("\n--- Create Blocked Period 1 ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    block_id = response.get_json()["blocked_time"]["id"]

    # Test 5: Create adjacent blocked period
    response = client.post(
        "/api/blocked-time/",
        json={
            "start_time": "2027-01-10T11:00:00+05:30",
            "end_time": "2027-01-10T12:00:00+05:30",
            "reason": "Lunch break"
        }
    )
    print("\n--- Create Adjacent Blocked Period ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    adjacent_block_id = response.get_json()["blocked_time"]["id"]

    # Test 6: Overlapping blocked period
    response = client.post(
        "/api/blocked-time/",
        json={
            "start_time": "2027-01-10T10:30:00+05:30",
            "end_time": "2027-01-10T12:30:00+05:30",
            "reason": "Overlap test"
        }
    )
    print("\n--- Overlapping Blocked Period ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 7: Invalid timestamp format
    response = client.post(
        "/api/blocked-time/",
        json={
            "start_time": "invalid",
            "end_time": "2027-01-10T13:00:00+05:30"
        }
    )
    print("\n--- Invalid Timestamp ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 8: Timestamp without timezone
    response = client.post(
        "/api/blocked-time/",
        json={
            "start_time": "2027-01-10T13:00:00",
            "end_time": "2027-01-10T14:00:00"
        }
    )
    print("\n--- Timestamp Without Timezone ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 9: Invalid time range
    response = client.post(
        "/api/blocked-time/",
        json={
            "start_time": "2027-01-10T15:00:00+05:30",
            "end_time": "2027-01-10T14:00:00+05:30"
        }
    )
    print("\n--- Invalid Time Range ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 10: Invalid reason type
    response = client.post(
        "/api/blocked-time/",
        json={
            "start_time": "2027-01-10T13:00:00+05:30",
            "end_time": "2027-01-10T14:00:00+05:30",
            "reason": 123
        }
    )
    print("\n--- Invalid Reason Type ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 11: Retrieve blocked periods
    response = client.get("/api/blocked-time/")
    print("\n--- Retrieval After Creation ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 12: Update first blocked period
    response = client.patch(
        f"/api/blocked-time/{block_id}",
        json={
            "start_time": "2027-01-10T08:00:00+05:30",
            "end_time": "2027-01-10T10:00:00+05:30",
            "reason": "Updated personal appointment"
        }
    )
    print("\n--- Update Blocked Period ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 13: Partial update
    response = client.patch(
        f"/api/blocked-time/{block_id}",
        json={
            "reason": "Updated reason only"
        }
    )
    print("\n--- Partial Update ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 14: Update with invalid timestamp
    response = client.patch(
        f"/api/blocked-time/{block_id}",
        json={
            "start_time": "invalid"
        }
    )
    print("\n--- Invalid Timestamp Update ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 15: Update with invalid time range
    response = client.patch(
        f"/api/blocked-time/{block_id}",
        json={
            "end_time": "2027-01-10T07:00:00+05:30"
        }
    )
    print("\n--- Invalid Time Range Update ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 16: Update with overlapping period
    response = client.patch(
        f"/api/blocked-time/{block_id}",
        json={
            "start_time": "2027-01-10T10:30:00+05:30",
            "end_time": "2027-01-10T11:30:00+05:30"
        }
    )
    print("\n--- Overlapping Update ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 17: Nonexistent blocked period
    response = client.patch(
        "/api/blocked-time/99999",
        json={
            "reason": "Does not exist"
        }
    )
    print("\n--- Nonexistent Blocked Period Update ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 18: Delete first blocked period
    response = client.delete(
        f"/api/blocked-time/{block_id}"
    )
    print("\n--- Delete Blocked Period 1 ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 19: Delete second blocked period
    response = client.delete(
        f"/api/blocked-time/{adjacent_block_id}"
    )
    print("\n--- Delete Blocked Period 2 ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 20: Delete nonexistent blocked period
    response = client.delete(
        "/api/blocked-time/99999"
    )
    print("\n--- Delete Nonexistent Blocked Period ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 21: Retrieve after deletion
    response = client.get("/api/blocked-time/")
    print("\n--- Retrieval After Deletion ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 22: Logout
    response = client.post("/api/auth/logout")
    print("\n--- Logout ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 23: Access after logout
    response = client.get("/api/blocked-time/")
    print("\n--- Access After Logout ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())