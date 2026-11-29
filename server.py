import base64
import email.encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import http.server
import json
import os
import re
import smtplib
import ssl
import sys
import threading
import time
import urllib.parse

PORT = 8000
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "requests.json")
CONFIG_FILE = os.path.join(BASE_DIR, "email_config.json")
LOGS_FILE = os.path.join(BASE_DIR, "email_logs.json")
CERT_DIR = os.path.join(BASE_DIR, "certificates")

os.makedirs(CERT_DIR, exist_ok=True)

CLIENT_QUEUES = []
CLIENT_LOCK = threading.Lock()

def load_json(filepath, default):
    if not os.path.exists(filepath):
        return default
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading {filepath}:", e)
        return default

def save_json(filepath, data):
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"Error saving {filepath}:", e)

def load_requests():
    return load_json(DATA_FILE, [])

def save_requests(requests_list):
    save_json(DATA_FILE, requests_list)

def load_email_config():
    return load_json(CONFIG_FILE, {
        "enabled": False,
        "smtp_server": "smtp.gmail.com",
        "smtp_port": 587,
        "use_tls": True,
        "smtp_user": "",
        "smtp_password": "",
        "sender_name": "Google Gemini Student Ambassador Program",
        "sender_email": ""
    })

def log_email_event(entry):
    logs = load_json(LOGS_FILE, [])
    logs.insert(0, entry)
    save_json(LOGS_FILE, logs[:200])

def broadcast_event(event_type, data):
    payload = f"event: {event_type}\ndata: {json.dumps(data)}\n\n"
    with CLIENT_LOCK:
        dead = []
        for q in CLIENT_QUEUES:
            try:
                q.append(payload)
            except Exception:
                dead.append(q)
        for d in dead:
            if d in CLIENT_QUEUES:
                CLIENT_QUEUES.remove(d)

def save_base64_certificate(base64_str, filename):
    if not base64_str:
        return None
    try:
        # Strip data URL scheme if present
        if "," in base64_str:
            base64_str = base64_str.split(",", 1)[1]
        image_bytes = base64.b64decode(base64_str)
        filepath = os.path.join(CERT_DIR, filename)
        with open(filepath, "wb") as f:
            f.write(image_bytes)
        return filepath
    except Exception as e:
        print("Error saving certificate image:", e)
        return None

def send_certificate_email(recipient_email, participant_name, college, verification_id, ambassador_name, ambassador_gid, cert_filepath, cert_url):
    config = load_email_config()
    sender_name = config.get("sender_name") or "Google Gemini Student Ambassador Program"
    sender_email = config.get("sender_email") or config.get("smtp_user") or "no-reply@gemini-gsa.internal"

    subject = f"Google Gemini Student Ambassador - Certificate of Participation Verified ({verification_id})"

    # Plain text version
    text_content = f"""Dear {participant_name},

Congratulations! Your completion of the Google Gemini Campus Product Trial has been officially verified and approved.

CERTIFICATE DETAILS:
• Recipient: {participant_name}
• College / University: {college}
• Verification ID: {verification_id}
• Host Ambassador: {ambassador_name} (GID: {ambassador_gid})
• Month Theme: Game On Night : Imagine The Impossible

Your official Certificate of Participation is attached to this email as a high-resolution PNG image.
You can also download or view your certificate directly using the following link:
{cert_url}

Keep exploring and building with Google Gemini!

Warm regards,
{ambassador_name}
Google Student Ambassador
{sender_name}
"""

    # HTML rich styled version
    html_content = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background: #f8faff; color: #202124; margin: 0; padding: 24px; }}
    .container {{ max-width: 600px; margin: 0 auto; background: #ffffff; border-radius: 20px; border: 1px solid #e2e8f0; overflow: hidden; box-shadow: 0 4px 12px rgba(0,0,0,0.04); }}
    .header {{ background: linear-gradient(135deg, #1A73E8, #346BF1); padding: 32px; color: #ffffff; text-align: center; }}
    .header h1 {{ margin: 12px 0 4px 0; font-size: 22px; font-weight: 700; letter-spacing: -0.5px; }}
    .header p {{ margin: 0; font-size: 13px; opacity: 0.9; }}
    .body {{ padding: 32px; }}
    .card {{ background: #f8faff; border-radius: 14px; border: 1px solid #dbeafe; padding: 20px; margin: 20px 0; }}
    .card-row {{ display: flex; justify-content: space-between; padding: 6px 0; font-size: 13px; border-bottom: 1px solid #edf2f7; }}
    .card-row:last-child {{ border-bottom: none; }}
    .label {{ color: #718096; font-weight: 500; }}
    .value {{ color: #1a202c; font-weight: 700; text-align: right; }}
    .btn {{ display: inline-block; background: #346BF1; color: #ffffff !important; text-decoration: none; padding: 12px 28px; border-radius: 12px; font-weight: 700; font-size: 13px; margin: 12px 0; text-align: center; }}
    .footer {{ padding: 20px 32px; background: #f8faff; border-top: 1px solid #edf2f7; font-size: 11px; color: #718096; text-align: center; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <div style="font-size: 11px; font-weight: 700; letter-spacing: 1px; text-transform: uppercase;">Google Gemini Student Ambassador</div>
      <h1>Certificate of Participation</h1>
      <p>Campus Product Trial &amp; Gemini Exploration</p>
    </div>
    <div class="body">
      <p>Dear <strong>{participant_name}</strong>,</p>
      <p>Congratulations! Your completion of the Google Gemini Campus Product Trial has been officially verified and approved by your campus ambassador.</p>
      
      <div class="card">
        <table style="width: 100%; border-collapse: collapse; font-size: 13px;">
          <tr>
            <td style="padding: 6px 0; color: #64748b; font-weight: 600;">Recipient:</td>
            <td style="padding: 6px 0; color: #0f172a; font-weight: 700; text-align: right;">{participant_name}</td>
          </tr>
          <tr>
            <td style="padding: 6px 0; color: #64748b; font-weight: 600;">Institution:</td>
            <td style="padding: 6px 0; color: #0f172a; font-weight: 700; text-align: right;">{college}</td>
          </tr>
          <tr>
            <td style="padding: 6px 0; color: #64748b; font-weight: 600;">Verification ID:</td>
            <td style="padding: 6px 0; color: #346BF1; font-weight: 700; text-align: right; font-family: monospace;">{verification_id}</td>
          </tr>
          <tr>
            <td style="padding: 6px 0; color: #64748b; font-weight: 600;">Host Ambassador:</td>
            <td style="padding: 6px 0; color: #0f172a; font-weight: 700; text-align: right;">{ambassador_name} (GID: {ambassador_gid})</td>
          </tr>
        </table>
      </div>

      <p style="font-size: 13px; line-height: 1.6; color: #334155;">
        <strong>Your official Certificate of Participation is attached to this email as a high-resolution PNG image.</strong>
      </p>

      <div style="text-align: center; margin: 24px 0;">
        <a href="{cert_url}" class="btn" target="_blank">View / Download Certificate Online</a>
      </div>

      <p style="font-size: 12px; color: #64748b;">
        Keep exploring, testing, and building the impossible with Google Gemini!
      </p>
    </div>
    <div class="footer">
      Google Student Ambassador Program • Verified by {ambassador_name} (GID: {ambassador_gid})
    </div>
  </div>
</body>
</html>
"""

    log_entry = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "recipient": recipient_email,
        "participantName": participant_name,
        "verificationId": verification_id,
        "ambassador": ambassador_name,
        "certificateFile": os.path.basename(cert_filepath) if cert_filepath else None,
        "certificateUrl": cert_url
    }

    if not config.get("enabled"):
        log_entry["status"] = "saved_locally_smtp_disabled"
        log_entry["note"] = "SMTP is not enabled. Certificate was saved on server and link generated."
        log_email_event(log_entry)
        return {
            "success": True,
            "emailSent": False,
            "smtpConfigured": False,
            "message": "Certificate generated and saved on server. Configure SMTP in settings to send emails automatically."
        }

    smtp_server = config.get("smtp_server", "smtp.gmail.com")
    smtp_port = int(config.get("smtp_port", 587))
    smtp_user = config.get("smtp_user", "")
    smtp_password = config.get("smtp_password", "")
    use_tls = config.get("use_tls", True)

    if not smtp_user or not smtp_password:
        log_entry["status"] = "credentials_missing"
        log_email_event(log_entry)
        return {
            "success": True,
            "emailSent": False,
            "smtpConfigured": False,
            "message": "SMTP credentials missing. Certificate saved on server."
        }

    try:
        msg = MIMEMultipart("mixed")
        msg["From"] = f"{sender_name} <{sender_email}>"
        msg["To"] = recipient_email
        msg["Subject"] = subject

        # Attach text & HTML alternative parts
        msg_alt = MIMEMultipart("alternative")
        msg_alt.attach(MIMEText(text_content, "plain", "utf-8"))
        msg_alt.attach(MIMEText(html_content, "html", "utf-8"))
        msg.attach(msg_alt)

        # Attach certificate file if exists
        if cert_filepath and os.path.exists(cert_filepath):
            with open(cert_filepath, "rb") as f:
                attachment = MIMEBase("image", "png")
                attachment.set_payload(f.read())
                email.encoders.encode_base64(attachment)
                attach_name = os.path.basename(cert_filepath)
                attachment.add_header("Content-Disposition", f'attachment; filename="{attach_name}"')
                attachment.add_header("Content-ID", f"<{attach_name}>")
                msg.attach(attachment)

        # Connect and send
        if smtp_port == 465:
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL(smtp_server, smtp_port, context=context, timeout=15) as server:
                server.login(smtp_user, smtp_password)
                server.sendmail(sender_email, [recipient_email], msg.as_string())
        else:
            with smtplib.SMTP(smtp_server, smtp_port, timeout=15) as server:
                if use_tls:
                    context = ssl.create_default_context()
                    server.starttls(context=context)
                server.login(smtp_user, smtp_password)
                server.sendmail(sender_email, [recipient_email], msg.as_string())

        log_entry["status"] = "sent_successfully"
        log_email_event(log_entry)
        return {
            "success": True,
            "emailSent": True,
            "smtpConfigured": True,
            "message": f"Certificate emailed directly to {recipient_email} with PNG attached!"
        }

    except Exception as err:
        print("SMTP Send Error:", err)
        log_entry["status"] = "send_failed"
        log_entry["error"] = str(err)
        log_email_event(log_entry)
        return {
            "success": True,
            "emailSent": False,
            "smtpConfigured": True,
            "error": str(err),
            "message": f"SMTP Error: {str(err)}. Certificate was saved on server."
        }

class GSAHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)

        if parsed.path == "/api/requests":
            requests_list = load_requests()
            data = json.dumps(requests_list).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            self.end_headers()
            self.wfile.write(data)
            return

        elif parsed.path == "/api/email-config":
            cfg = load_email_config()
            safe_cfg = {
                "enabled": cfg.get("enabled", False),
                "smtp_server": cfg.get("smtp_server", "smtp.gmail.com"),
                "smtp_port": cfg.get("smtp_port", 587),
                "use_tls": cfg.get("use_tls", True),
                "smtp_user": cfg.get("smtp_user", ""),
                "has_password": bool(cfg.get("smtp_password")),
                "sender_name": cfg.get("sender_name", ""),
                "sender_email": cfg.get("sender_email", "")
            }
            data = json.dumps(safe_cfg).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        elif parsed.path == "/api/email-logs":
            logs = load_json(LOGS_FILE, [])
            data = json.dumps(logs[:50]).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        elif parsed.path == "/api/requests/stream":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.end_headers()

            q = []
            with CLIENT_LOCK:
                CLIENT_QUEUES.append(q)

            initial_data = json.dumps({"type": "init", "requests": load_requests()})
            try:
                self.wfile.write(f"data: {initial_data}\n\n".encode("utf-8"))
                self.wfile.flush()
            except Exception:
                with CLIENT_LOCK:
                    if q in CLIENT_QUEUES:
                        CLIENT_QUEUES.remove(q)
                return

            try:
                while True:
                    if q:
                        msg = q.pop(0)
                        self.wfile.write(msg.encode("utf-8"))
                        self.wfile.flush()
                    else:
                        time.sleep(0.5)
            except (BrokenPipeError, ConnectionResetError):
                pass
            finally:
                with CLIENT_LOCK:
                    if q in CLIENT_QUEUES:
                        CLIENT_QUEUES.remove(q)
            return

        super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8") if content_length > 0 else "{}"
        try:
            payload = json.loads(body)
        except Exception:
            payload = {}

        if parsed.path == "/api/email-config":
            current = load_email_config()
            current["enabled"] = bool(payload.get("enabled", current.get("enabled", False)))
            current["smtp_server"] = payload.get("smtp_server") or current.get("smtp_server", "smtp.gmail.com")
            current["smtp_port"] = int(payload.get("smtp_port") or current.get("smtp_port", 587))
            current["use_tls"] = bool(payload.get("use_tls", current.get("use_tls", True)))
            current["smtp_user"] = payload.get("smtp_user") or current.get("smtp_user", "")
            if payload.get("smtp_password"):
                current["smtp_password"] = payload.get("smtp_password")
            current["sender_name"] = payload.get("sender_name") or current.get("sender_name", "")
            current["sender_email"] = payload.get("sender_email") or current.get("sender_email", "")

            # Optional test email
            test_result = None
            if payload.get("test_recipient"):
                test_result = send_certificate_email(
                    recipient_email=payload["test_recipient"],
                    participant_name="Test Recipient",
                    college="GSA Test Campus",
                    verification_id="GSA-TEST-000",
                    ambassador_name=current.get("sender_name", "GSA Ambassador"),
                    ambassador_gid="000",
                    cert_filepath=None,
                    cert_url=f"http://localhost:{PORT}"
                )

            save_json(CONFIG_FILE, current)
            resp = json.dumps({"success": True, "config": current, "testResult": test_result}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)
            return

        elif parsed.path == "/api/requests":
            requests_list = load_requests()
            req_id = payload.get("id") or ("GSA-REQ-" + str(int(time.time() * 1000)))
            payload["id"] = req_id
            payload["requestedAt"] = payload.get("requestedAt") or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            payload["status"] = payload.get("status", "pending")

            existing_idx = next((i for i, r in enumerate(requests_list) if r.get("id") == req_id or (r.get("participantEmail") and r.get("participantEmail") == payload.get("participantEmail"))), None)
            if existing_idx is not None:
                requests_list[existing_idx] = payload
            else:
                requests_list.insert(0, payload)

            save_requests(requests_list)
            broadcast_event("new_request", payload)

            resp_data = json.dumps({"success": True, "request": payload, "requests": requests_list}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp_data)))
            self.end_headers()
            self.wfile.write(resp_data)
            return

        elif parsed.path in ["/api/requests/approve", "/api/send-certificate"]:
            requests_list = load_requests()
            req_id = payload.get("id") or payload.get("requestId")
            target = next((r for r in requests_list if r.get("id") == req_id), None)

            if not target and payload.get("participantEmail"):
                target = next((r for r in requests_list if r.get("participantEmail") == payload.get("participantEmail")), None)

            if not target:
                target = payload
                requests_list.insert(0, target)

            target["status"] = "approved"
            target["decidedAt"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            if not target.get("verificationId"):
                target["verificationId"] = payload.get("verificationId") or ("GSA-PT-" + os.urandom(3).hex().upper())

            # Save base64 certificate image if provided
            cert_filename = None
            cert_filepath = None
            cert_url = None

            safe_name = re.sub(r"[^a-zA-Z0-9]", "_", target.get("participantName", "Participant"))
            ver_id = target.get("verificationId")
            cert_filename = f"GSA_Certificate_{safe_name}_{ver_id}.png"

            host_header = self.headers.get("Host", f"localhost:{PORT}")
            cert_url = payload.get("verifyUrl") or f"http://{host_header}/certificates/{cert_filename}"
            target["certificateUrl"] = cert_url

            cert_b64 = payload.get("certificateImageBase64") or payload.get("certificateBase64")
            if cert_b64:
                cert_filepath = save_base64_certificate(cert_b64, cert_filename)
                target["certificateFile"] = cert_filename

            save_requests(requests_list)
            broadcast_event("request_approved", target)

            # Send email with certificate attachment
            email_result = send_certificate_email(
                recipient_email=target.get("participantEmail"),
                participant_name=target.get("participantName"),
                college=target.get("participantCollege", "Student Participant"),
                verification_id=target.get("verificationId"),
                ambassador_name=payload.get("ambassadorName") or target.get("ambassadorName") or "Ambassador",
                ambassador_gid=payload.get("ambassadorGid") or target.get("ambassadorGid") or "965",
                cert_filepath=cert_filepath,
                cert_url=cert_url
            )

            target["emailStatus"] = email_result.get("status")
            save_requests(requests_list)

            resp_data = json.dumps({
                "success": True,
                "request": target,
                "requests": requests_list,
                "emailResult": email_result,
                "certificateUrl": cert_url,
                "certificateFilename": cert_filename
            }).encode("utf-8")

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp_data)))
            self.end_headers()
            self.wfile.write(resp_data)
            return

        elif parsed.path == "/api/requests/reject":
            requests_list = load_requests()
            req_id = payload.get("id")
            target = next((r for r in requests_list if r.get("id") == req_id), None)
            if target:
                target["status"] = "rejected"
                target["decidedAt"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                save_requests(requests_list)
                broadcast_event("request_rejected", target)

            resp_data = json.dumps({"success": True, "request": target, "requests": requests_list}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp_data)))
            self.end_headers()
            self.wfile.write(resp_data)
            return

        self.send_response(404)
        self.end_headers()

def run_server():
    os.chdir(BASE_DIR)
    server_address = ("", PORT)
    httpd = http.server.ThreadingHTTPServer(server_address, GSAHandler)
    print(f"GSA Real-Time Server running at http://localhost:{PORT}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()

if __name__ == "__main__":
    run_server()
