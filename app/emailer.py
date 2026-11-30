"""Send the notes and PDF by email using SMTP."""
import smtplib
from email.message import EmailMessage
from app import config


def send_notes(to_email, meeting, pdf_path):
    """Returns a short status message (never crashes the app)."""
    if not config.SMTP_HOST or not config.SMTP_USER:
        return "Email not sent: SMTP is not configured."

    msg = EmailMessage()
    msg["Subject"] = "Meeting Notes: " + meeting["title"]
    msg["From"] = config.SMTP_FROM
    msg["To"] = to_email
    body = "Hi,\n\nHere are your meeting notes.\n\nSUMMARY\n%s\n\nDECISIONS\n%s\n\nACTION ITEMS\n%s\n\nThe full transcript is in the attached PDF.\n\n- MeetNote" % (
        meeting["summary"], meeting["decisions"] or "None", meeting["actions"] or "None")
    msg.set_content(body)

    with open(pdf_path, "rb") as f:
        msg.add_attachment(f.read(), maintype="application", subtype="pdf",
                           filename="meeting_%s.pdf" % meeting["id"])
    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=30) as server:
            server.starttls()
            server.login(config.SMTP_USER, config.SMTP_PASSWORD)
            server.send_message(msg)
        return "Email sent to " + to_email
    except Exception as error:
        return "Email failed: %s" % error
