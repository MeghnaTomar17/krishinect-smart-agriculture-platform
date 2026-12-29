"""Provider-neutral email delivery with an explicit test-only memory adapter."""

import asyncio
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage as SMTPMessage
from html import escape
from pathlib import Path
from typing import Protocol

from app.core.config import get_settings


class EmailDeliveryUnavailable(RuntimeError):
    pass


@dataclass(frozen=True)
class OutgoingEmail:
    recipient: str
    subject: str
    text: str
    html: str | None = None
    brand_png: bytes | None = None


BRAND_CID = "krishinect-brand@local"
BRAND_PNG = Path(__file__).resolve().parents[1] / "assets" / "brand-symbol.png"


def account_action_email(recipient: str, action: str, link: str) -> OutgoingEmail:
    """Build the same single-use action email in accessible plain text and HTML."""
    if action == "verify-email":
        subject = "Verify your KrishiNect email"
        title = "Confirm your email address"
        description = "Verify your email to activate your KrishiNect account."
        button = "Verify email"
        expiry = "24 hours"
    elif action == "reset-password":
        subject = "Reset your KrishiNect password"
        title = "Reset your password"
        description = "Use the secure link to choose a new password for your KrishiNect account."
        button = "Reset password"
        expiry = "30 minutes"
    else:
        raise ValueError("Unsupported account email action")
    # Keep the URL last in plaintext for existing mail clients and action-link consumers.
    text = (f"KrishiNect\n\n{title}\n\n{description}\n\n"
            f"This link is single-use and expires in {expiry}. If you did not request this, ignore this email.\n\n"
            f"{link}")
    safe_link = escape(link, quote=True)
    # Embed a local PNG by content ID (no external image fetch or tracking).
    # The visible wordmark stays intact even if an email client hides images.
    try:
        brand_png = BRAND_PNG.read_bytes()
    except OSError:
        brand_png = None
    brand_image = (f'<img src="cid:{BRAND_CID}" width="36" height="36" alt="" '
                   'style="vertical-align:middle;border:0;margin-right:9px" />') if brand_png else ""
    html = f'''<!doctype html><html lang="en"><body style="margin:0;background:#f3f0e5;color:#101c16;font-family:Arial,sans-serif">
<div style="max-width:560px;margin:auto;padding:24px"><div style="background:#142b23;color:#f3f0e5;padding:22px 28px;font:bold 28px Georgia,serif">{brand_image}KrishiNect</div>
<div style="background:#fbf9f0;border:1px solid #d3d7c9;padding:28px"><h1 style="font:700 26px Georgia,serif;color:#142b23;margin-top:0">{title}</h1>
<p style="line-height:1.6">{description}</p><p style="margin:24px 0"><a href="{safe_link}" style="display:inline-block;background:#142b23;color:#f3f0e5;padding:14px 20px;text-decoration:none;border-radius:7px;font-weight:bold">{button}</a></p>
<p style="line-height:1.6;color:#52655b">This link is single-use and expires in {expiry}. If you did not request this action, ignore this email.</p>
<p style="font-size:13px;overflow-wrap:anywhere">If the button does not work, use this link: <a href="{safe_link}" style="color:#355744">{safe_link}</a></p></div></div></body></html>'''
    return OutgoingEmail(recipient=recipient, subject=subject, text=text, html=html, brand_png=brand_png)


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
        _require_smtp_configuration(settings)

        def deliver() -> None:
            outgoing = SMTPMessage()
            outgoing["From"] = settings.SMTP_FROM_EMAIL
            outgoing["To"] = message.recipient
            outgoing["Subject"] = message.subject
            outgoing.set_content(message.text)
            if message.html:
                outgoing.add_alternative(message.html, subtype="html")
                if message.brand_png:
                    html_part = outgoing.get_body(preferencelist=("html",))
                    if html_part is not None:
                        html_part.add_related(message.brand_png, maintype="image", subtype="png",
                                              cid=f"<{BRAND_CID}>", disposition="inline", filename="krishinect-brand.png")
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as smtp:
                smtp.starttls(context=ssl.create_default_context())
                smtp.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD.get_secret_value())
                smtp.send_message(outgoing)

        await asyncio.to_thread(deliver)


_memory_sender = MemoryEmailSender()


def _require_smtp_configuration(settings) -> None:
    """Reject missing or blank settings before an account action is created."""
    fields = (settings.SMTP_HOST, settings.SMTP_USERNAME, settings.SMTP_FROM_EMAIL)
    if not all(value and value.strip() for value in fields) or not (
        settings.SMTP_PASSWORD and settings.SMTP_PASSWORD.get_secret_value().strip()
    ):
        raise EmailDeliveryUnavailable("SMTP configuration is incomplete")


def get_email_sender() -> EmailSender:
    settings = get_settings()
    if settings.EMAIL_PROVIDER == "memory":
        if settings.APP_ENV != "test":
            raise EmailDeliveryUnavailable("The in-memory email provider is test-only")
        return _memory_sender
    if settings.EMAIL_PROVIDER == "smtp":
        _require_smtp_configuration(settings)
        return SMTPEmailSender()
    raise EmailDeliveryUnavailable("Email delivery is not configured")
