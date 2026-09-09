from typing import List, Dict, Any, Optional, Union
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import smtplib
import threading
from queue import Queue
import logging
from datetime import datetime

from app.config import settings


class EmailService:
    """Email service with async support"""

    def __init__(self):
        self.smtp_server = settings.EMAIL.MAIL_SERVER
        self.smtp_port = settings.EMAIL.MAIL_PORT
        self.use_tls = settings.EMAIL.MAIL_USE_TLS
        self.username = settings.EMAIL.MAIL_USERNAME
        self.password = settings.EMAIL.MAIL_PASSWORD
        self.default_sender = str(settings.EMAIL.MAIL_DEFAULT_SENDER)

        self.queue = Queue()
        self._running = False
        self._sent_count = 0
        self._last_reset = datetime.now()

        # Start background worker if async is enabled
        if settings.EMAIL.MAIL_ASYNC:
            self._start_worker()

    def _start_worker(self):
        """Start background email worker"""
        if self._running:
            return

        self._running = True
        thread = threading.Thread(target=self._worker_loop, daemon=True)
        thread.start()
        logging.info("Email worker started")

    def _worker_loop(self):
        """Process emails in background"""
        while self._running:
            try:
                email_task = self.queue.get(timeout=5)
                if email_task:
                    self._send_email_sync(
                        email_task['to'],
                        email_task['subject'],
                        email_task['html_body'],
                        email_task.get('text_body'),
                        email_task.get('sender')
                    )

                    # Track sent emails
                    self._sent_count += 1

                    # Reset counter if hour has passed
                    if (datetime.now() - self._last_reset).seconds > 3600:
                        self._sent_count = 0
                        self._last_reset = datetime.now()

                    # Check daily limit
                    if self._sent_count > settings.EMAIL.MAIL_MAX_EMAILS:
                        logging.warning(f"Daily email limit reached: {self._sent_count}")

            except Exception as e:
                if not self._running:
                    break
                logging.error(f"Email worker error: {str(e)}")

    def send_email(self, to: Union[str, List[str]],
                   subject: str,
                   html_body: str,
                   text_body: Optional[str] = None,
                   sender: Optional[str] = None) -> bool:
        """Send email (synchronous or asynchronous)"""
        if settings.EMAIL.MAIL_ASYNC:
            # Queue for background sending
            self.queue.put({
                'to': to,
                'subject': subject,
                'html_body': html_body,
                'text_body': text_body,
                'sender': sender
            })
            return True
        else:
            # Send synchronously
            return self._send_email_sync(to, subject, html_body, text_body, sender)

    def _send_email_sync(self, to: Union[str, List[str]],
                         subject: str,
                         html_body: str,
                         text_body: Optional[str] = None,
                         sender: Optional[str] = None) -> bool:
        """Send email synchronously"""
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = sender or self.default_sender
            msg['To'] = ', '.join([to] if isinstance(to, str) else to)
            msg['X-Mailer'] = 'Portfolio App'
            msg['Date'] = datetime.now().strftime('%a, %d %b %Y %H:%M:%S %z')

            # Add text body
            if text_body:
                msg.attach(MIMEText(text_body, 'plain'))

            # Add HTML body
            if html_body:
                msg.attach(MIMEText(html_body, 'html'))

            # Connect to SMTP server
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.ehlo()

            if self.use_tls:
                server.starttls()
                server.ehlo()

            # Login if credentials provided
            if self.username and self.password:
                server.login(self.username, self.password)

            # Send email
            server.send_message(msg)
            server.quit()

            logging.info(f"Email sent to {msg['To']}: {subject}")
            return True

        except Exception as e:
            logging.error(f"Email sending failed: {str(e)}")
            return False

    def send_template(self, to: Union[str, List[str]],
                      template_name: str,
                      context: Dict[str, Any],
                      subject: Optional[str] = None) -> bool:
        """Send email using a template"""
        html_body = self._render_template(template_name, context)
        text_body = self._render_template(f"{template_name}_text", context)

        if not subject:
            subject = context.get('subject', 'Email from Portfolio')

        return self.send_email(to, subject, html_body, text_body)

    def _render_template(self, template_name: str, context: Dict[str, Any]) -> str:
        """Render email template"""
        # Simple template rendering
        template = f"Template: {template_name}\nContext: {context}"
        return template

    def stop_worker(self):
        """Stop background email worker"""
        self._running = False


class EmailManager:
    """Manager for email templates and sending"""

    @staticmethod
    def send_contact_confirmation(name: str, email: str) -> bool:
        """Send contact form confirmation"""
        service = EmailService()

        subject = f"Thank you for contacting us, {name}!"
        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: #007bff; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; background: #f9f9f9; }}
                .footer {{ text-align: center; padding: 10px; color: #666; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Thank You!</h1>
                </div>
                <div class="content">
                    <p>Dear {name},</p>
                    <p>Thank you for contacting us. We have received your message and will get back to you shortly.</p>
                    <p>Best regards,<br>Portfolio Team</p>
                </div>
                <div class="footer">
                    <p>This is an automated response. Please do not reply to this email.</p>
                </div>
            </div>
        </body>
        </html>
        """

        return service.send_email(email, subject, html_body)

    @staticmethod
    def send_admin_notification(name: str, email: str, message: str, subject: str = None) -> bool:
        """Send admin notification for new contact"""
        service = EmailService()

        email_subject = subject or f"New Contact Message from {name}"
        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: #28a745; color: white; padding: 20px; }}
                .content {{ padding: 20px; background: #f9f9f9; }}
                .message {{ background: white; padding: 15px; border-left: 4px solid #28a745; margin: 10px 0; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>New Contact Message</h1>
                </div>
                <div class="content">
                    <p><strong>Name:</strong> {name}</p>
                    <p><strong>Email:</strong> {email}</p>
                    <div class="message">
                        <p><strong>Message:</strong></p>
                        <p>{message}</p>
                    </div>
                </div>
            </div>
        </body>
        </html>
        """

        return service.send_email(settings.EMAIL.MAIL_DEFAULT_SENDER, email_subject, html_body)

    @staticmethod
    def send_password_reset(email: str, reset_token: str) -> bool:
        """Send password reset email"""
        service = EmailService()

        subject = "Password Reset Request"
        reset_link = f"{settings.SEO.SITE_URL}/auth/reset-password?token={reset_token}"

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: #dc3545; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; background: #f9f9f9; }}
                .button {{ display: inline-block; padding: 12px 24px; background: #007bff; color: white; 
                          text-decoration: none; border-radius: 4px; margin: 10px 0; }}
                .footer {{ text-align: center; padding: 10px; color: #666; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Password Reset</h1>
                </div>
                <div class="content">
                    <p>You requested a password reset. Click the link below to reset your password:</p>
                    <p style="text-align: center;">
                        <a href="{reset_link}" class="button">Reset Password</a>
                    </p>
                    <p>Or copy and paste this link into your browser:</p>
                    <p><a href="{reset_link}">{reset_link}</a></p>
                    <p>This link will expire in 1 hour.</p>
                    <p>If you didn't request this, please ignore this email.</p>
                </div>
                <div class="footer">
                    <p>This is an automated message. Please do not reply.</p>
                </div>
            </div>
        </body>
        </html>
        """

        return service.send_email(email, subject, html_body)

    @staticmethod
    def send_welcome_email(email: str, name: str) -> bool:
        """Send welcome email to new user"""
        service = EmailService()

        subject = f"Welcome to {settings.SEO.SITE_NAME}, {name}!"
        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: #28a745; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; background: #f9f9f9; }}
                .footer {{ text-align: center; padding: 10px; color: #666; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Welcome!</h1>
                </div>
                <div class="content">
                    <p>Dear {name},</p>
                    <p>Welcome to {settings.SEO.SITE_NAME}! We're excited to have you on board.</p>
                    <p>You can now explore our app, view projects, and get in touch with us.</p>
                    <p>Best regards,<br>The Team</p>
                </div>
                <div class="footer">
                    <p>&copy; {datetime.now().year} {settings.SEO.SITE_NAME}. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """

        return service.send_email(email, subject, html_body)