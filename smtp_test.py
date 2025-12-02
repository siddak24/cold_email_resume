# smtp_test.py
import os
import smtplib

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("EMAIL_USER")
SMTP_PASS = os.getenv("EMAIL_PASSWORD")

print("SMTP_USER:", SMTP_USER is not None)
print("SMTP_PASS:", SMTP_PASS is not None)

try:
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as server:
        server.set_debuglevel(1)
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(SMTP_USER, SMTP_PASS)
        print("LOGIN OK")
except Exception as e:
    print("LOGIN FAILED:", type(e), e)
