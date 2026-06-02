import smtplib
import os


def send_email(status, pipeline_id):
    sender = os.getenv("EMAIL_SENDER")
    password = os.getenv("EMAIL_PASSWORD")
    receiver = os.getenv("EMAIL_RECEIVER")

    if not all([sender, password, receiver]):
        print("Email notifications not configured. Set EMAIL_SENDER, EMAIL_PASSWORD, EMAIL_RECEIVER in .env")
        return

    message = f"""Subject: Pipeline {status}

Pipeline ID: {pipeline_id}
Status: {status}
"""

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender, password)
        server.sendmail(sender, receiver, message)
        server.quit()
        print(f"Email notification sent for pipeline {pipeline_id}")
    except Exception as e:
        print(f"Failed to send email notification: {e}")