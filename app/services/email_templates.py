from html import escape


def booking_confirmation_email(
    customer_name,
    business_name,
    service_name,
    start_time,
    end_time
):
    customer_name = escape(str(customer_name))
    business_name = escape(str(business_name))
    service_name = escape(str(service_name))
    start_time = escape(str(start_time))
    end_time = escape(str(end_time))

    return f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto;
                padding:24px;color:#333;">
        <h2 style="color:#4F46E5;">Appointment Confirmed!</h2>

        <p>Hello {customer_name},</p>

        <p>Your appointment has been successfully booked.</p>

        <div style="background:#f4f4f8;padding:20px;border-radius:8px;">
            <h3>{business_name}</h3>
            <p><strong>Service:</strong> {service_name}</p>
            <p><strong>Starts:</strong> {start_time}</p>
            <p><strong>Ends:</strong> {end_time}</p>
        </div>

        <p>Please keep this email for your reference.</p>

        <p>Thank you for using Appointly!</p>
    </div>
    """


def cancellation_confirmation_email(
    customer_name,
    business_name,
    service_name,
    start_time
):
    customer_name = escape(str(customer_name))
    business_name = escape(str(business_name))
    service_name = escape(str(service_name))
    start_time = escape(str(start_time))

    return f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto;
                padding:24px;color:#333;">
        <h2 style="color:#DC2626;">Appointment Cancelled</h2>

        <p>Hello {customer_name},</p>

        <p>Your appointment has been cancelled.</p>

        <div style="background:#f4f4f8;padding:20px;border-radius:8px;">
            <h3>{business_name}</h3>
            <p><strong>Service:</strong> {service_name}</p>
            <p><strong>Appointment time:</strong> {start_time}</p>
        </div>

        <p>If this cancellation was unexpected, please contact the business.</p>

        <p>Thank you for using Appointly.</p>
    </div>
    """
