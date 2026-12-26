"""Provider-neutral email delivery with an explicit test-only memory adapter."""

import asyncio
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage as SMTPMessage
from typing import Protocol

from app.core.config import get_settings


class EmailDeliveryUnavailable(RuntimeError):
    pass


@dataclass(frozen=True)
class OutgoingEmail:
    recipient: str
    subject: str
    text: str


class EmailSender(Protocol):
    async def send(self, message: OutgoingEmail) -> None: ...


class MemoryEmailSender:
    """Capture messages in memory; permitted only in the test environment."""

    def __init__(self) -> None:
        self.messages: list[OutgoingEmail] = []

    async def send(self, message: OutgoingEmail) -> None:
        self.messages.append(message)


class SMTPEmailSender:
    async def send(self, message: OutgoingEmail) -> None:
        settings = get_settings()
        if not all((settings.SMTP_HOST, settings.SMTP_USERNAME, settings.SMTP_PASSWORD, settings.SMTP_FROM_EMAIL)):
            raise EmailDeliveryUnavailable("SMTP configuration is incomplete")

        def deliver() -> None:
            outgoing = SMTPMessage()
            outgoing["From"] = settings.SMTP_FROM_EMAIL
            outgoing["To"] = message.recipient
            outgoing["Subject"] = message.subject
            outgoing.set_content(message.text)
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as smtp:
                smtp.starttls(context=ssl.create_default_context())
                smtp.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD.get_secret_value())
                smtp.send_message(outgoing)

        await asyncio.to_thread(deliver)


_memory_sender = MemoryEmailSender()


def get_email_sender() -> EmailSender:
    settings = get_settings()
    if settings.EMAIL_PROVIDER == "memory":
        if settings.APP_ENV != "test":
            raise EmailDeliveryUnavailable("The in-memory email provider is test-only")
        return _memory_sender
    if settings.EMAIL_PROVIDER == "smtp":
        return SMTPEmailSender()
    raise EmailDeliveryUnavailable("Email delivery is not configured")
