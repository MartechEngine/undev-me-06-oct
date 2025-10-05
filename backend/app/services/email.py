import smtplib
import ssl
from email.message import EmailMessage
from typing import Optional

from app.core.config import settings


def send_email(to_email: str, subject: str, text_body: str, html_body: Optional[str] = None) -> None:
    msg = EmailMessage()
    msg["From"] = settings.SMTP_FROM
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(text_body)
    if html_body:
        msg.add_alternative(html_body, subtype="html")

    context = ssl.create_default_context()

    # Mock provider (MailHog) path: simple SMTP, no TLS, no auth
    if getattr(settings, "USE_MOCK_EMAIL_SERVICE", False):
        host = getattr(settings, "MAILHOG_HOST", "localhost")
        port = getattr(settings, "MAILHOG_PORT", 1025)
        with smtplib.SMTP(host, port) as server:
            server.send_message(msg)
        return

    # Real SMTP configuration
    host = settings.SMTP_HOST
    port = settings.SMTP_PORT
    use_tls = bool(getattr(settings, "SMTP_USE_TLS", True))

    # If not using STARTTLS, prefer SSL for port 465, else plain SMTP
    use_ssl = not use_tls and str(port) == "465"

    if use_tls:
        with smtplib.SMTP(host, port) as server:
            server.starttls(context=context)
            if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.send_message(msg)
    elif use_ssl:
        with smtplib.SMTP_SSL(host, port, context=context) as server:
            if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.send_message(msg)
    else:
        with smtplib.SMTP(host, port) as server:
            if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.send_message(msg)




