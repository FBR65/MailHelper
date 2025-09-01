"""
Example Notification Plugin
Sends notifications for various events
"""

import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any, List
from datetime import datetime

from ..core.plugin_manager import NotificationPlugin, PluginInfo

logger = logging.getLogger(__name__)


class NotificationPlugin(NotificationPlugin):
    """Example plugin for sending notifications"""

    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.smtp_server = self.config.get("smtp_server", "smtp.gmail.com")
        self.smtp_port = self.config.get("smtp_port", 587)
        self.smtp_username = self.config.get("smtp_username", "")
        self.smtp_password = self.config.get("smtp_password", "")
        self.from_email = self.config.get("from_email", "")
        self.to_emails = self.config.get("to_emails", [])
        self.enable_desktop = self.config.get("enable_desktop", True)

    def initialize(self) -> bool:
        """Initialize the plugin"""
        logger.info("Initializing Notification Plugin")

        # Validate configuration
        if not self.from_email:
            logger.error("From email address not configured")
            return False

        if not self.to_emails:
            logger.error("No recipient emails configured")
            return False

        if not self.smtp_username or not self.smtp_password:
            logger.warning(
                "SMTP credentials not configured - email notifications will be disabled"
            )

        return True

    def get_info(self) -> PluginInfo:
        """Return plugin information"""
        return PluginInfo(
            name="NotificationPlugin",
            version="1.0.0",
            description="Sends notifications for various events",
            author="MailHelper Team",
            dependencies=[],
            entry_point="src.plugins.example_notification_plugin.NotificationPlugin",
        )

    def get_config_schema(self) -> Dict[str, Any]:
        """Return configuration schema"""
        return {
            "smtp_server": {
                "type": "string",
                "description": "SMTP server address",
                "default": "smtp.gmail.com",
            },
            "smtp_port": {
                "type": "integer",
                "description": "SMTP server port",
                "default": 587,
            },
            "smtp_username": {"type": "string", "description": "SMTP username"},
            "smtp_password": {"type": "string", "description": "SMTP password"},
            "from_email": {"type": "string", "description": "Sender email address"},
            "to_emails": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Recipient email addresses",
                "default": [],
            },
            "enable_desktop": {
                "type": "boolean",
                "description": "Enable desktop notifications",
                "default": True,
            },
        }

    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate plugin configuration"""
        required_fields = ["from_email", "to_emails"]

        for field in required_fields:
            if field in config:
                if field == "to_emails" and not isinstance(config[field], list):
                    return False
                elif not config[field]:
                    return False

        if "smtp_port" in config:
            try:
                port = int(config["smtp_port"])
                return 1 <= port <= 65535
            except (ValueError, TypeError):
                return False

        return True

    def get_notification_channels(self) -> List[str]:
        """Return available notification channels"""
        channels = []

        if self.smtp_username and self.smtp_password:
            channels.append("email")

        if self.enable_desktop:
            channels.append("desktop")

        return channels

    def send_notification(self, message: str, **kwargs) -> bool:
        """Send notification"""
        try:
            channel = kwargs.get("channel", "email")
            subject = kwargs.get("subject", "MailHelper Notification")
            recipient = kwargs.get("recipient")

            if channel == "email":
                return self._send_email_notification(message, subject, recipient)
            elif channel == "desktop":
                return self._send_desktop_notification(message, subject)
            else:
                logger.error(f"Unknown notification channel: {channel}")
                return False

        except Exception as e:
            logger.error(f"Error sending notification: {e}")
            return False

    def _send_email_notification(
        self, message: str, subject: str, recipient: str = None
    ) -> bool:
        """Send email notification"""
        try:
            if not self.smtp_username or not self.smtp_password:
                logger.error("SMTP credentials not configured")
                return False

            # Create message
            msg = MIMEMultipart()
            msg["From"] = self.from_email
            msg["To"] = recipient or ", ".join(self.to_emails)
            msg["Subject"] = subject

            # Add body
            msg.attach(MIMEText(message, "plain", "utf-8"))

            # Send email
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.smtp_username, self.smtp_password)

            text = msg.as_string()
            server.sendmail(self.from_email, self.to_emails, text)
            server.quit()

            logger.info(f"Email notification sent to {self.to_emails}")
            return True

        except Exception as e:
            logger.error(f"Error sending email notification: {e}")
            return False

    def _send_desktop_notification(self, message: str, subject: str) -> bool:
        """Send desktop notification"""
        try:
            # Try to use different methods for desktop notifications
            import platform

            if platform.system() == "Windows":
                return self._send_windows_notification(message, subject)
            elif platform.system() == "Darwin":  # macOS
                return self._send_macos_notification(message, subject)
            else:  # Linux
                return self._send_linux_notification(message, subject)

        except Exception as e:
            logger.error(f"Error sending desktop notification: {e}")
            return False

    def _send_windows_notification(self, message: str, subject: str) -> bool:
        """Send Windows desktop notification"""
        try:
            import win10toast

            toaster = win10toast.Toaster()
            toaster.show_toast(subject, message, duration=10)
            return True
        except ImportError:
            logger.warning("win10toast not available for Windows notifications")
            return False
        except Exception as e:
            logger.error(f"Error sending Windows notification: {e}")
            return False

    def _send_macos_notification(self, message: str, subject: str) -> bool:
        """Send macOS desktop notification"""
        try:
            import subprocess

            script = f'display notification "{message}" with title "{subject}"'
            subprocess.run(["osascript", "-e", script], check=True)
            return True
        except Exception as e:
            logger.error(f"Error sending macOS notification: {e}")
            return False

    def _send_linux_notification(self, message: str, subject: str) -> bool:
        """Send Linux desktop notification"""
        try:
            import subprocess

            subprocess.run(["notify-send", subject, message], check=True)
            return True
        except Exception as e:
            logger.error(f"Error sending Linux notification: {e}")
            return False

    def on_new_mail(self, mail_data: Dict[str, Any]) -> None:
        """Hook for new mail events"""
        subject = mail_data.get("subject", "No Subject")
        sender = mail_data.get("sender", "Unknown Sender")

        message = f"New mail received from {sender}: {subject}"

        # Send notification
        self.send_notification(
            message=message, subject=f"New Mail: {subject[:50]}...", channel="email"
        )

        # Also send desktop notification if enabled
        if self.enable_desktop:
            self.send_notification(
                message=message, subject="New Mail", channel="desktop"
            )

    def on_mail_processed(self, mail_data: Dict[str, Any]) -> None:
        """Hook for mail processed events"""
        subject = mail_data.get("subject", "No Subject")

        message = f"Mail processed: {subject}"

        # Send desktop notification if enabled
        if self.enable_desktop:
            self.send_notification(
                message=message, subject="Mail Processed", channel="desktop"
            )

    def on_error(self, error_message: str, **kwargs) -> None:
        """Hook for error events"""
        # Send error notification
        self.send_notification(
            message=f"Error occurred: {error_message}",
            subject="MailHelper Error",
            channel="email",
        )

        # Also send desktop notification if enabled
        if self.enable_desktop:
            self.send_notification(
                message=f"Error occurred: {error_message}",
                subject="Error",
                channel="desktop",
            )
