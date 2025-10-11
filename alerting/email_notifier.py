"""
Email Notification Service
Send alerts via SMTP
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict
from loguru import logger

from config import Config


class EmailNotifier:
    """
    Send email notifications
    """
    
    def __init__(self):
        self.config = Config()
        self.smtp_host = self.config.SMTP_HOST
        self.smtp_port = self.config.SMTP_PORT
        self.smtp_user = self.config.SMTP_USER
        self.smtp_password = self.config.SMTP_PASSWORD
        self.from_email = self.config.ALERT_EMAIL_FROM
        self.use_tls = self.config.SMTP_USE_TLS
    
    def send_email(
        self,
        to_addresses: List[str],
        subject: str,
        body: str,
        html_body: Optional[str] = None
    ) -> bool:
        """
        Send email
        
        Args:
            to_addresses: List of recipient email addresses
            subject: Email subject
            body: Plain text body
            html_body: Optional HTML body
        
        Returns:
            True if successful, False otherwise
        """
        if not self.smtp_user or not self.smtp_password:
            logger.warning("SMTP credentials not configured")
            return False
        
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['From'] = self.from_email
            msg['To'] = ', '.join(to_addresses)
            msg['Subject'] = subject
            
            # Add plain text part
            text_part = MIMEText(body, 'plain')
            msg.attach(text_part)
            
            # Add HTML part if provided
            if html_body:
                html_part = MIMEText(html_body, 'html')
                msg.attach(html_part)
            
            # Connect and send
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
            
            logger.info(f"Email sent to {len(to_addresses)} recipients")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False
    
    def send_alert_email(
        self,
        alert: Dict,
        recipients: List[str]
    ) -> bool:
        """
        Send alert email
        
        Args:
            alert: Alert dictionary
            recipients: List of email addresses
        
        Returns:
            True if successful
        """
        subject = f"[{alert['severity'].upper()}] Crop Monitoring Alert: {alert['type']}"
        
        # Plain text body
        body = f"""
Crop Monitoring Alert
=====================

Type: {alert['type']}
Severity: {alert['severity'].upper()}
Action Required: {'Yes' if alert.get('action_required') else 'No'}

Message:
{alert['message']}

Details:
"""
        
        for key, value in alert.get('details', {}).items():
            body += f"  {key}: {value}\n"
        
        body += f"\nTimestamp: {alert.get('timestamp', 'N/A')}\n"
        
        # HTML body
        html_body = f"""
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; }}
        .alert-box {{
            border: 2px solid {'#dc3545' if alert['severity'] in ['high', 'critical'] else '#ffc107'};
            border-radius: 5px;
            padding: 20px;
            margin: 20px 0;
            background-color: {'#f8d7da' if alert['severity'] in ['high', 'critical'] else '#fff3cd'};
        }}
        .severity {{ 
            font-weight: bold;
            color: {'#721c24' if alert['severity'] in ['high', 'critical'] else '#856404'};
        }}
        .details {{ 
            background-color: #f8f9fa;
            padding: 10px;
            border-radius: 3px;
            margin-top: 10px;
        }}
    </style>
</head>
<body>
    <h2>Crop Monitoring Alert</h2>
    
    <div class="alert-box">
        <h3>{alert['type'].replace('_', ' ').title()}</h3>
        <p class="severity">Severity: {alert['severity'].upper()}</p>
        <p><strong>Action Required:</strong> {'Yes' if alert.get('action_required') else 'No'}</p>
        
        <p><strong>Message:</strong><br>{alert['message']}</p>
        
        <div class="details">
            <strong>Details:</strong>
            <ul>
"""
        
        for key, value in alert.get('details', {}).items():
            html_body += f"<li><strong>{key}:</strong> {value}</li>"
        
        html_body += f"""
            </ul>
        </div>
    </div>
    
    <p><small>Timestamp: {alert.get('timestamp', 'N/A')}</small></p>
</body>
</html>
"""
        
        return self.send_email(recipients, subject, body, html_body)
    
    def send_summary_email(
        self,
        summary_text: str,
        recipients: List[str],
        subject: str = "Crop Monitoring Summary"
    ) -> bool:
        """
        Send summary report email
        
        Args:
            summary_text: Summary text
            recipients: List of email addresses
            subject: Email subject
        
        Returns:
            True if successful
        """
        return self.send_email(recipients, subject, summary_text)


def main():
    """Example usage"""
    notifier = EmailNotifier()
    
    # Example alert
    alert = {
        'type': 'pest_infestation',
        'severity': 'high',
        'message': 'High pest activity detected',
        'action_required': True,
        'details': {
            'pest_count': 45,
            'field': 'Field A'
        }
    }
    
    # Send alert
    # success = notifier.send_alert_email(alert, ['farmer@example.com'])
    # print(f"Email sent: {success}")
    
    print("Email notifier initialized")


if __name__ == '__main__':
    main()
