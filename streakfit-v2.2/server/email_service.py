import os
import json
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

CONFIG_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "database", "email_config.json")

DEFAULT_CONFIG = {
    "smtp_enabled": False,
    "smtp_host": "smtp.gmail.com",
    "smtp_port": 587,
    "smtp_user": "",
    "smtp_password": "",
    "from_name": "STREAK.FIT Biometrics"
}

def load_email_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    save_email_config(DEFAULT_CONFIG)
    return DEFAULT_CONFIG

def save_email_config(cfg):
    os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)

def build_otp_html_email(recipient_email: str, code: str, action: str = "register") -> str:
    title = "VERIFICATION PROTOCOL" if action == "register" else "PASSKEY RECOVERY PROTOCOL"
    desc = "Confirm your athlete credentials to activate your AI Biomechanics telemetry account." if action == "register" else "Use this cryptographic OTP to reset your biometric passkey."

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <style>
            body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #0a0e17; color: #dfe2f0; margin: 0; padding: 24px; }}
            .container {{ max-width: 560px; margin: 0 auto; background: #0f131d; border: 1px solid #1b2029; border-radius: 16px; overflow: hidden; box-shadow: 0 10px 30px rgba(0,0,0,0.5); }}
            .header {{ background: linear-gradient(135deg, #1b2029, #0f131d); padding: 28px; text-align: center; border-bottom: 1px solid #262a34; }}
            .logo {{ font-size: 26px; font-weight: 800; color: #dfe2f0; letter-spacing: -0.5px; margin: 0; }}
            .logo-accent {{ color: #00f0ff; }}
            .subtitle {{ font-size: 11px; text-transform: uppercase; letter-spacing: 2px; color: #849495; margin-top: 4px; }}
            .content {{ padding: 32px 28px; }}
            .headline {{ font-size: 20px; font-weight: 700; color: #ffffff; margin-bottom: 12px; }}
            .desc {{ font-size: 14px; line-height: 22px; color: #b9cacb; margin-bottom: 24px; }}
            .code-box {{ background: #171c25; border: 1px solid #00f0ff; border-radius: 12px; padding: 20px; text-align: center; margin: 24px 0; }}
            .code {{ font-family: 'Courier New', Courier, monospace; font-size: 38px; font-weight: 800; letter-spacing: 12px; color: #00f0ff; text-shadow: 0 0 15px rgba(0,240,255,0.4); margin: 0; padding-left: 12px; }}
            .code-sub {{ font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px; color: #65f2b5; margin-top: 8px; }}
            .footer {{ background: #0a0e17; padding: 20px; text-align: center; font-size: 11px; color: #849495; border-top: 1px solid #171c25; }}
            .badge {{ display: inline-block; padding: 3px 10px; border-radius: 20px; background: rgba(0,240,255,0.1); color: #00f0ff; font-size: 11px; font-weight: 600; text-transform: uppercase; margin-bottom: 12px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <div class="logo">STREAK<span class="logo-accent">.FIT</span></div>
                <div class="subtitle">AI Computer Vision Biomechanics</div>
            </div>
            <div class="content">
                <div class="badge">Security Dispatch</div>
                <div class="headline">{title}</div>
                <div class="desc">{desc} Enter the 6-digit cryptographic security code below in your STREAK.FIT terminal:</div>
                <div class="code-box">
                    <div class="code">{code}</div>
                    <div class="code-sub">Valid for 10 minutes • Single Use</div>
                </div>
                <div class="desc" style="font-size: 12px; color: #849495;">
                    If you did not request this verification code, please ignore this transmission. Your account credentials remain protected.
                </div>
            </div>
            <div class="footer">
                STREAK.FIT Biomechanics Platform &bull; Computer Vision Physical Activity Assessment
            </div>
        </div>
    </body>
    </html>
    """

def send_real_email(recipient_email: str, code: str, action: str = "register"):
    cfg = load_email_config()
    
    # Check if SMTP is enabled and configured
    if not cfg.get("smtp_enabled") or not cfg.get("smtp_user") or not cfg.get("smtp_password"):
        return {
            "sent": False,
            "reason": "SMTP is not configured yet. Please configure your sender email in Settings or email_config.json.",
            "code": code
        }

    try:
        host = cfg.get("smtp_host", "smtp.gmail.com")
        port = int(cfg.get("smtp_port", 587))
        user = cfg.get("smtp_user")
        pwd = cfg.get("smtp_password").replace(" ", "")  # Clean up Google App Password spaces
        from_name = cfg.get("from_name", "STREAK.FIT Biometrics")

        subject = f"[STREAK.FIT] Your Verification Code: {code}" if action == "register" else f"[STREAK.FIT] Reset Passkey Code: {code}"

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{from_name} <{user}>"
        msg["To"] = recipient_email

        # Plaintext and HTML body
        text_content = f"STREAK.FIT Verification Code: {code}\nThis code will expire in 10 minutes."
        html_content = build_otp_html_email(recipient_email, code, action)

        msg.attach(MIMEText(text_content, "plain"))
        msg.attach(MIMEText(html_content, "html"))

        with smtplib.SMTP(host, port, timeout=12) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(user, pwd)
            server.send_message(msg)

        print(f"[+] [REAL EMAIL SENT] Successfully sent verification email to {recipient_email} via {host}:{port}")
        return {
            "sent": True,
            "message": f"Real email dispatched successfully to {recipient_email}"
        }

    except Exception as e:
        err_msg = str(e)
        print(f"[-] [SMTP ERROR] Failed to send email to {recipient_email}: {err_msg}")
        return {
            "sent": False,
            "reason": f"SMTP Error: {err_msg}",
            "code": code
        }

def test_smtp_connection(host, port, user, password, test_recipient):
    try:
        pwd = password.replace(" ", "")
        with smtplib.SMTP(host, int(port), timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(user, pwd)

            msg = MIMEText("This is a test email from STREAK.FIT Biomechanics System. Your SMTP configuration is working perfectly!", "plain")
            msg["Subject"] = "[STREAK.FIT] SMTP Test Verification Successful"
            msg["From"] = f"STREAK.FIT <{user}>"
            msg["To"] = test_recipient
            server.send_message(msg)

        return True, f"Connection successful! A test email has been sent to {test_recipient}."
    except Exception as e:
        return False, f"SMTP Connection Failed: {str(e)}"
