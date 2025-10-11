"""
Alert Manager
Centralized alert management and routing
"""

from typing import List, Dict, Optional
from datetime import datetime
from loguru import logger

from config import Config
from alerting.email_notifier import EmailNotifier
from alerting.sms_notifier import SMSNotifier
from alerting.telegram_notifier import TelegramNotifier


class AlertManager:
    """
    Manage and route alerts to appropriate channels
    """
    
    def __init__(self):
        self.config = Config()
        
        # Initialize notifiers
        self.email_notifier = EmailNotifier()
        self.sms_notifier = SMSNotifier()
        self.telegram_notifier = TelegramNotifier()
        
        # Alert history
        self.alert_history = []
    
    def send_alert(
        self,
        alert: Dict,
        recipients: Optional[Dict[str, List[str]]] = None,
        channels: Optional[List[str]] = None
    ) -> Dict[str, bool]:
        """
        Send alert through specified channels
        
        Args:
            alert: Alert dictionary with type, severity, message, etc.
            recipients: Dictionary with channel names and recipient lists
            channels: List of channels to use ('email', 'sms', 'telegram')
        
        Returns:
            Dictionary with success status per channel
        """
        if channels is None:
            channels = ['email']  # Default to email
        
        if recipients is None:
            recipients = {}
        
        logger.info(f"Sending alert: {alert['type']} - {alert['severity']}")
        
        results = {}
        
        # Email notification
        if 'email' in channels:
            email_recipients = recipients.get('email', [])
            if email_recipients:
                success = self.email_notifier.send_alert_email(alert, email_recipients)
                results['email'] = success
            else:
                logger.warning("No email recipients specified")
                results['email'] = False
        
        # SMS notification
        if 'sms' in channels:
            sms_recipients = recipients.get('sms', [])
            if sms_recipients:
                success = self.sms_notifier.send_alert_sms(alert, sms_recipients)
                results['sms'] = success
            else:
                logger.warning("No SMS recipients specified")
                results['sms'] = False
        
        # Telegram notification
        if 'telegram' in channels:
            telegram_recipients = recipients.get('telegram', [])
            if telegram_recipients:
                success = self.telegram_notifier.send_alert_message(alert, telegram_recipients)
                results['telegram'] = success
            else:
                logger.warning("No Telegram recipients specified")
                results['telegram'] = False
        
        # Log alert
        self._log_alert(alert, results)
        
        return results
    
    def send_batch_alerts(
        self,
        alerts: List[Dict],
        recipients: Optional[Dict[str, List[str]]] = None,
        channels: Optional[List[str]] = None
    ) -> List[Dict[str, bool]]:
        """
        Send multiple alerts
        
        Args:
            alerts: List of alert dictionaries
            recipients: Recipients dictionary
            channels: Channels to use
        
        Returns:
            List of result dictionaries
        """
        results = []
        
        for alert in alerts:
            result = self.send_alert(alert, recipients, channels)
            results.append(result)
        
        return results
    
    def send_daily_summary(
        self,
        summary_data: Dict,
        recipients: Dict[str, List[str]]
    ):
        """
        Send daily summary report
        
        Args:
            summary_data: Summary statistics
            recipients: Recipients dictionary
        """
        logger.info("Sending daily summary")
        
        # Format summary
        summary_text = self._format_summary(summary_data)
        
        # Send via email
        if 'email' in recipients:
            self.email_notifier.send_summary_email(
                summary_text,
                recipients['email'],
                subject="Daily Crop Monitoring Summary"
            )
        
        # Send via Telegram
        if 'telegram' in recipients:
            self.telegram_notifier.send_message(
                summary_text,
                recipients['telegram']
            )
    
    def _format_summary(self, summary_data: Dict) -> str:
        """Format summary data as text"""
        lines = [
            "=== Daily Crop Monitoring Summary ===",
            f"Date: {datetime.now().strftime('%Y-%m-%d')}",
            "",
            f"Images Processed: {summary_data.get('images_processed', 0)}",
            f"Total Pests Detected: {summary_data.get('total_pests', 0)}",
            f"Alerts Generated: {summary_data.get('total_alerts', 0)}",
            "",
            "Pest Distribution:",
        ]
        
        for pest_type, count in summary_data.get('pest_distribution', {}).items():
            lines.append(f"  - {pest_type}: {count}")
        
        lines.extend([
            "",
            "Crop Distribution:",
        ])
        
        for crop_type, stats in summary_data.get('crop_distribution', {}).items():
            lines.append(f"  - {crop_type}: {stats.get('percentage', 0):.1f}%")
        
        lines.extend([
            "",
            f"Average NDVI: {summary_data.get('avg_ndvi', 0):.2f}",
            f"Fields with Stress: {summary_data.get('stressed_fields', 0)}",
        ])
        
        return "\n".join(lines)
    
    def _log_alert(self, alert: Dict, results: Dict[str, bool]):
        """Log alert to history"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'alert': alert,
            'delivery_results': results
        }
        
        self.alert_history.append(log_entry)
        
        # Keep only last 1000 alerts in memory
        if len(self.alert_history) > 1000:
            self.alert_history = self.alert_history[-1000:]
    
    def get_alert_history(
        self,
        limit: int = 100,
        severity: Optional[str] = None
    ) -> List[Dict]:
        """
        Get alert history
        
        Args:
            limit: Maximum number of alerts to return
            severity: Filter by severity level
        
        Returns:
            List of alert log entries
        """
        history = self.alert_history
        
        if severity:
            history = [
                entry for entry in history
                if entry['alert'].get('severity') == severity
            ]
        
        return history[-limit:]


def main():
    """Example usage"""
    manager = AlertManager()
    
    # Example alert
    alert = {
        'type': 'pest_infestation',
        'severity': 'high',
        'message': 'High pest activity detected in Field A',
        'action_required': True,
        'details': {
            'field_id': 'field_a',
            'pest_count': 45,
            'pest_types': ['aphids', 'beetles']
        }
    }
    
    # Send alert
    # results = manager.send_alert(
    #     alert,
    #     recipients={
    #         'email': ['farmer@example.com'],
    #         'sms': ['+1234567890']
    #     },
    #     channels=['email', 'sms']
    # )
    
    print("Alert manager initialized")


if __name__ == '__main__':
    main()
