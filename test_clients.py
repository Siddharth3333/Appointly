from app import create_app
from app.extensions import db
from app.models import Client

app = create_app()

with app.test_client() as client:

    # Test 1: Unauthenticated access
    response = client.get("/api/clients/")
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

    # Test 3: Retrieve clients
    response = client.get("/api/clients/")
    print("\n--- Initial Client Retrieval ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 4: Create client
    response = client.post(
        "/api/clients/",
        json={
            "name": "Test Client",
            "email": "testclient@appontly.com",
            "phone": "+91 9876543210",
            "notes": "Initial client test"
        }
    )
    print("\n--- Client Creation ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    client_id = response.get_json()["client"]["id"]

    # Test 5: Duplicate email
    response = client.post(
        "/api/clients/",
        json={
            "name": "Duplicate Client",
            "email": "testclient@appontly.com"
        }
    )
    print("\n--- Duplicate Email ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 6: Invalid name
    response = client.post(
        "/api/clients/",
        json={
            "name": " ",
            "email": "invalidname@appontly.com"
        }
    )
    print("\n--- Invalid Name ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 7: Invalid email
    response = client.post(
        "/api/clients/",
        json={
            "name": "Invalid Email Client",
            "email": "not-an-email"
        }
    )
    print("\n--- Invalid Email ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 8: Invalid phone type
    response = client.post(
        "/api/clients/",
        json={
            "name": "Invalid Phone Client",
            "email": "phone@appontly.com",
            "phone": 12345
        }
    )
    print("\n--- Invalid Phone ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 9: Update client
    response = client.patch(
        f"/api/clients/{client_id}",
        json={
            "name": "Updated Test Client",
            "phone": "+91 9000000000",
            "notes": "Updated client information"
        }
    )
    print("\n--- Client Update ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 10: Invalid update
    response = client.patch(
        f"/api/clients/{client_id}",
        json={
            "name": ""
        }
    )
    print("\n--- Invalid Update ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Create a second client for duplicate email update testing
    second_response = client.post(
        "/api/clients/",
        json={
            "name": "Second Test Client",
            "email": "secondclient@appontly.com"
        }
    )

    second_client_id = second_response.get_json()["client"]["id"]

    # Test 11: Update first client to second client's email
    response = client.patch(
        f"/api/clients/{client_id}",
        json={
            "email": "secondclient@appontly.com"
        }
    )
    print("\n--- Duplicate Email Update ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Clean up second client
    client.delete(
        f"/api/clients/{second_client_id}"
    )

# Test 12: Retrieve clients after update
    response = client.get("/api/clients/")
    print("\n--- Client Retrieval After Update ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 13: Nonexistent client
    response = client.patch(
        "/api/clients/99999",
        json={"name": "Nobody"}
    )
    print("\n--- Nonexistent Client ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 14: Delete client
    response = client.delete(
        f"/api/clients/{client_id}"
    )
    print("\n--- Client Deletion ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 15: Delete nonexistent client
    response = client.delete(
        "/api/clients/99999"
    )
    print("\n--- Delete Nonexistent Client ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 16: Logout
    response = client.post("/api/auth/logout")
    print("\n--- Logout ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())

    # Test 17: Access after logout
    response = client.get("/api/clients/")
    print("\n--- Access After Logout ---")
    print("Status:", response.status_code)
    print("Response:", response.get_json())
