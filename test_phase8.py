from unittest.mock import patch

from app import create_app
from app.services.email_service import send_email
from app.services.email_templates import (
    booking_confirmation_email,
    cancellation_confirmation_email
)

app = create_app()
passed = 0
failed = 0


def test(name, result, expected):
    global passed, failed

    if result == expected:
        print(f"PASS: {name}")
        passed += 1
    else:
        print(f"FAIL: {name} | Expected {expected}, got {result}")
        failed += 1


with app.app_context():

    # ------------------------------------------------
    # EMAIL CONFIGURATION
    # ------------------------------------------------

    app.config["RESEND_API_KEY"] = None

    result = send_email(
        "test@example.com",
        "Test Subject",
        "<p>Test</p>"
    )

    test("Reject email without API key", result, False)

    app.config["RESEND_API_KEY"] = "test_api_key"

    # ------------------------------------------------
    # INPUT VALIDATION
    # ------------------------------------------------

    result = send_email(None, "Test Subject", "<p>Test</p>")
    test("Reject missing recipient", result, False)

    result = send_email(
        "test@example.com",
        None,
        "<p>Test</p>"
    )
    test("Reject missing subject", result, False)

    result = send_email(
        "test@example.com",
        "Test Subject",
        None
    )
    test("Reject missing HTML content", result, False)

    # ------------------------------------------------
    # MOCKED RESEND SUCCESS
    # ------------------------------------------------

    with patch("app.services.email_service.resend.Emails.send") as mock_send:

        mock_send.return_value = {"id": "mock_email_id"}

        result = send_email(
            "test@example.com",
            "Test Subject",
            "<p>Hello</p>"
        )

        test("Mocked email submission", result, True)

        test(
            "Resend called once",
            mock_send.call_count,
            1
        )

    # ------------------------------------------------
    # MOCKED RESEND FAILURE
    # ------------------------------------------------

    with patch("app.services.email_service.resend.Emails.send") as mock_send:

        mock_send.side_effect = Exception("Simulated API failure")

        result = send_email(
            "test@example.com",
            "Test Subject",
            "<p>Hello</p>"
        )

        test("Handle email provider failure", result, False)

    # ------------------------------------------------
    # BOOKING EMAIL TEMPLATE
    # ------------------------------------------------

    booking_html = booking_confirmation_email(
        customer_name="<script>alert(1)</script>",
        business_name="Test Business",
        service_name="Consultation",
        start_time="2027-01-04T10:00:00Z",
        end_time="2027-01-04T10:30:00Z"
    )

    test(
        "Booking template generated",
        isinstance(booking_html, str) and len(booking_html) > 0,
        True
    )

    test(
        "Booking template escapes HTML input",
        "<script>" not in booking_html,
        True
    )

    test(
        "Booking template includes service",
        "Consultation" in booking_html,
        True
    )

    # ------------------------------------------------
    # CANCELLATION EMAIL TEMPLATE
    # ------------------------------------------------

    cancellation_html = cancellation_confirmation_email(
        customer_name="Test Customer",
        business_name="Test Business",
        service_name="Consultation",
        start_time="2027-01-04T10:00:00Z"
    )

    test(
        "Cancellation template generated",
        isinstance(cancellation_html, str) and len(cancellation_html) > 0,
        True
    )

    test(
        "Cancellation template includes cancellation message",
        "cancelled" in cancellation_html.lower(),
        True
    )


print("\n===================================")
print("PHASE 8 EMAIL SERVICE TEST RESULTS")
print("===================================")
print("Passed:", passed)
print("Failed:", failed)
print("===================================")
