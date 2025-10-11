"""
Telegram Notification Service
Send alerts via Telegram Bot
"""

from typing import List, Dict
from loguru import logger

try:
    from telegram import Bot
    from telegram.error import TelegramError
    TELEGRAM_AVAILABLE = True
except ImportError:
    TELEGRAM_AVAILABLE = False
    logger.warning("python-telegram-bot not installed. Telegram features unavailable.")

from config import Config


class TelegramNotifier:
    """
    Send notifications via Telegram Bot
    """
    
    def __init__(self):
        self.config = Config()
        self.bot_token = self.config.TELEGRAM_BOT_TOKEN
        self.default_chat_id = self.config.TELEGRAM_CHAT_ID
        
        self.bot = None
        
        if TELEGRAM_AVAILABLE and self.bot_token:
            self.bot = Bot(token=self.bot_token)
            logger.info("Telegram bot initialized")
        else:
            logger.warning("Telegram not configured")
    
    def send_message(
        self,
        message: str,
        chat_ids: List[str]
    ) -> bool:
        """
        Send message to Telegram chats
        
        Args:
            message: Message text
            chat_ids: List of chat IDs
        
        Returns:
            True if all messages sent successfully
        """
        if not self.bot:
            logger.error("Telegram bot not initialized")
            return False
        
        success = True
        
        for chat_id in chat_ids:
            try:
                self.bot.send_message(
                    chat_id=chat_id,
                    text=message,
                    parse_mode='Markdown'
                )
                logger.info(f"Telegram message sent to {chat_id}")
            except TelegramError as e:
                logger.error(f"Failed to send Telegram message to {chat_id}: {e}")
                success = False
        
        return success
    
    def send_alert_message(
        self,
        alert: Dict,
        chat_ids: List[str]
    ) -> bool:
        """
        Send alert message
        
        Args:
            alert: Alert dictionary
            chat_ids: List of chat IDs
        
        Returns:
            True if successful
        """
        # Format message with Markdown
        severity_emoji = {
            'low': '🟢',
            'moderate': '🟡',
            'high': '🟠',
            'critical': '🔴'
        }
        
        emoji = severity_emoji.get(alert['severity'], '⚠️')
        
        message = f"""
{emoji} *CROP MONITORING ALERT* {emoji}

*Type:* {alert['type'].replace('_', ' ').title()}
*Severity:* {alert['severity'].upper()}
*Action Required:* {'Yes' if alert.get('action_required') else 'No'}

*Message:*
{alert['message']}

*Details:*
"""
        
        for key, value in alert.get('details', {}).items():
            message += f"• *{key}:* {value}\n"
        
        return self.send_message(message, chat_ids)
    
    def send_photo(
        self,
        photo_path: str,
        caption: str,
        chat_ids: List[str]
    ) -> bool:
        """
        Send photo with caption
        
        Args:
            photo_path: Path to photo file
            caption: Photo caption
            chat_ids: List of chat IDs
        
        Returns:
            True if successful
        """
        if not self.bot:
            logger.error("Telegram bot not initialized")
            return False
        
        success = True
        
        for chat_id in chat_ids:
            try:
                with open(photo_path, 'rb') as photo:
                    self.bot.send_photo(
                        chat_id=chat_id,
                        photo=photo,
                        caption=caption,
                        parse_mode='Markdown'
                    )
                logger.info(f"Telegram photo sent to {chat_id}")
            except Exception as e:
                logger.error(f"Failed to send Telegram photo to {chat_id}: {e}")
                success = False
        
        return success


def main():
    """Example usage"""
    notifier = TelegramNotifier()
    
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
    # success = notifier.send_alert_message(alert, ['123456789'])
    # print(f"Telegram message sent: {success}")
    
    print("Telegram notifier initialized")


if __name__ == '__main__':
    main()
