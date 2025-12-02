import os
import smtplib
import traceback
from email.message import EmailMessage
from typing import Optional

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("EMAIL_USER")
SMTP_PASS = os.getenv("EMAIL_PASSWORD")

def send_email_with_attachment(
    to_email: str,
    subject: str,
    body: Optional[str] = None,
    html_body: Optional[str] = None,
    attachment_path: Optional[str] = None,
    attachment_bytes: Optional[bytes] = None,
    attachment_filename: Optional[str] = None,
    display_name: Optional[str] = None,
    **kwargs,  # absorb unexpected future args to avoid TypeError
):
    """
    Sends an email with optional HTML body and optional attachment using Gmail SMTP.
    - Uses EMAIL_USER and EMAIL_PASSWORD env vars (password = App Password).
    - Accepts:
        - attachment_path: path to file on disk
        - OR attachment_bytes: raw bytes of attachment
        - attachment_filename: overrides filename used in the attachment
    - Accepts html_body; will create multipart/alternative if provided.
    """
    if not SMTP_USER or not SMTP_PASS:
        raise RuntimeError("EMAIL_USER and EMAIL_PASSWORD environment variables must be set")

    # Build EmailMessage
    msg = EmailMessage()
    from_header = f"{display_name} <{SMTP_USER}>" if display_name else SMTP_USER
    msg["From"] = from_header
    msg["To"] = to_email
    msg["Subject"] = subject or ""

    # Set content: prefer plain+html alternative if html provided
    if html_body:
        plain = body or "Please view this message in an email-capable client."
        msg.set_content(plain)
        msg.add_alternative(html_body, subtype="html")
    else:
        msg.set_content(body or "")

    # Prepare attachment (prefer bytes over path if both provided)
    if attachment_bytes is not None or attachment_path is not None:
        try:
            if attachment_bytes is not None:
                data = attachment_bytes
                filename = attachment_filename or "attachment"
            else:
                # read from path
                with open(attachment_path, "rb") as f:
                    data = f.read()
                # derive filename if not provided
                filename = attachment_filename or attachment_path.split("\\")[-1].split("/")[-1]
            # Use generic application/octet-stream; change if you want specific types
            msg.add_attachment(data, maintype="application", subtype="octet-stream", filename=filename)
        except Exception as e:
            raise RuntimeError(f"Failed to attach file: {e}")

    # Send via SMTP
    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as server:
            server.set_debuglevel(1)   # set to 0 in production
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(SMTP_USER, SMTP_PASS)

            envelope_from = SMTP_USER  # use authenticated user as envelope-from
            server.send_message(msg, from_addr=envelope_from, to_addrs=[to_email])
            return {"ok": True, "smtp": "sent"}
    except smtplib.SMTPAuthenticationError as e:
        raise RuntimeError(f"SMTP authentication failed: {e}")
    except Exception as e:
        tb = traceback.format_exc()
        raise RuntimeError(f"SMTP send failed: {e}\n{tb}")
