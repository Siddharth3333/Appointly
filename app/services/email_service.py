import logging

import resend
from flask import current_app


logger = logging.getLogger(__name__)


def send_email(to_email, subject, html_content):
    """
    Send an email using Resend.

    Returns True if the email is successfully submitted.
    Returns False if email configuration or delivery submission fails.
    """

    api_key = current_app.config.get("RESEND_API_KEY")
    email_from = current_app.config.get("EMAIL_FROM")

    if not api_key:
        logger.warning("Email skipped: Resend API key is not configured.")
        return False

    if not to_email or not subject or not html_content:
        logger.warning("Email skipped: Missing required email fields.")
        return False

    try:
        resend.api_key = api_key

        response = resend.Emails.send({
            "from": email_from,
            "to": [to_email],
            "subject": subject,
            "html": html_content
        })

        if response:
            logger.info("Email submitted successfully to %s", to_email)
            return True

        logger.warning("Email submission returned an empty response.")
        return False

    except Exception:
        logger.exception("Failed to submit email to %s", to_email)
        return False
