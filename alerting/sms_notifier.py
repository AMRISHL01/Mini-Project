"""
SMS Notification Service
Send alerts via Twilio
"""

from typing import List, Dict
from loguru import logger

try:
    from twilio.rest import Client
    TWILIO_AVAILABLE = True
except ImportError:
    TWILIO_AVAILABLE = False
    logger.warning("twilio not installed. SMS features unavailable.")

from config import Config


class SMSNotifier:
    """
    Send SMS notifications via Twilio
    """
    
    def __init__(self):
        self.config = Config()
        self.account_sid = self.config.TWILIO_ACCOUNT_SID
        self.auth_token = self.config.TWILIO_AUTH_TOKEN
        self.from_number = self.config.TWILIO_PHONE_NUMBER
        
        self.client = None
        
        if TWILIO_AVAILABLE and self.account_sid and self.auth_token:
            self.client = Client(self.account_sid, self.auth_token)
            logger.info("Twilio client initialized")
        else:
            logger.warning("Twilio not configured")
    
    def send_sms(
        self,
        to_number: str,
        message: str
    ) -> bool:
        """
        Send SMS message
        
        Args:
            to_number: Recipient phone number (E.164 format)
            message: Message text
        
        Returns:
            True if successful
        """
        if not self.client:
            logger.error("Twilio client not initialized")
            return False
        
        try:
            message_obj = self.client.messages.create(
                body=message,
                from_=self.from_number,
                to=to_number
            )
            
            logger.info(f"SMS sent to {to_number}: {message_obj.sid}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send SMS to {to_number}: {e}")
            return False
    
    def send_alert_sms(
        self,
        alert: Dict,
        recipients: List[str]
    ) -> bool:
        """
        Send alert SMS to multiple recipients
        
        Args:
            alert: Alert dictionary
            recipients: List of phone numbers
        
        Returns:
            True if all messages sent successfully
        """
        # Format message (SMS has character limit)
        message = f"[{alert['severity'].upper()}] {alert['type'].replace('_', ' ').title()}: {alert['message']}"
        
        # Truncate if too long
        if len(message) > 160:
            message = message[:157] + "..."
        
        success = True
        for recipient in recipients:
            if not self.send_sms(recipient, message):
                success = False
        
        return success
    
    def send_batch_sms(
        self,
        messages: List[Dict[str, str]]
    ) -> List[bool]:
        """
        Send multiple SMS messages
        
        Args:
            messages: List of dicts with 'to' and 'message' keys
        
        Returns:
            List of success statuses
        """
        results = []
        
        for msg in messages:
            success = self.send_sms(msg['to'], msg['message'])
            results.append(success)
        
        return results


def main():
    """Example usage"""
    notifier = SMSNotifier()
    
    # Example alert
    alert = {
        'type': 'pest_infestation',
        'severity': 'high',
        'message': 'High pest activity detected in Field A'
    }
    
    # Send alert
    # success = notifier.send_alert_sms(alert, ['+1234567890'])
    # print(f"SMS sent: {success}")
    
    print("SMS notifier initialized")


if __name__ == '__main__':
    main()
