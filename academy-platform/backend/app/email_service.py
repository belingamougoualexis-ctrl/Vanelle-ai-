import smtplib
from email.message import EmailMessage
from .config import settings


def send_verification_email(recipient: str, token: str) -> None:
    required = (settings.smtp_host, settings.smtp_username, settings.smtp_password, settings.mail_from)
    if not all(required):
        raise RuntimeError("SMTP is not configured; verification email was not sent.")

    message = EmailMessage()
    message["Subject"] = "Verify your Lucky Languages Academy account"
    message["From"] = settings.mail_from
    message["To"] = recipient
    url = f"{settings.public_app_url.rstrip('/')}/auth/verify?token={token}"
    message.set_content(
        "Welcome to Lucky Languages Academy.\n\n"
        f"Verify your email address using this link: {url}\n\n"
        "If you did not create this account, you can ignore this message."
    )
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
        smtp.starttls()
        smtp.login(settings.smtp_username, settings.smtp_password)
        smtp.send_message(message)
