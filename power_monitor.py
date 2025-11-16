#!/usr/bin/env python3
"""
Power Monitor Service
Monitors laptop power status and sends email notifications when unplugged.
"""

import os
import time
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import json
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/var/log/power_monitor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('PowerMonitor')

class PowerMonitor:
    def __init__(self, config_path='/etc/power_monitor/config.json'):
        """Initialize the power monitor with configuration."""
        self.config = self.load_config(config_path)
        self.last_notification_time = 0
        self.notification_interval = 30 * 60  # 30 minutes in seconds
        self.check_interval = 60  # Check every minute
        
    def load_config(self, config_path):
        """Load configuration from JSON file."""
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
            
            # Validate required fields
            required_fields = ['email_from', 'email_to', 'email_password']
            for field in required_fields:
                if field not in config:
                    raise ValueError(f"Missing required field: {field}")
            
            logger.info(f"Configuration loaded successfully from {config_path}")
            return config
        except FileNotFoundError:
            logger.error(f"Configuration file not found: {config_path}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in configuration file: {e}")
            raise
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            raise
    
    def is_plugged_in(self):
        """Check if the laptop is plugged in by reading power supply status."""
        try:
            # Check multiple power supply paths
            power_supply_paths = [
                '/sys/class/power_supply/AC/online',
                '/sys/class/power_supply/AC0/online',
                '/sys/class/power_supply/ACAD/online',
                '/sys/class/power_supply/ADP1/online',
            ]
            
            for path in power_supply_paths:
                if os.path.exists(path):
                    with open(path, 'r') as f:
                        status = f.read().strip()
                        logger.debug(f"Power status from {path}: {status}")
                        return status == '1'
            
            # Alternative: Check battery status
            battery_status_path = '/sys/class/power_supply/BAT0/status'
            if os.path.exists(battery_status_path):
                with open(battery_status_path, 'r') as f:
                    status = f.read().strip()
                    logger.debug(f"Battery status: {status}")
                    # If charging or full, assume plugged in
                    return status in ['Charging', 'Full']
            
            logger.warning("No power supply status file found")
            return None
        except Exception as e:
            logger.error(f"Error checking power status: {e}")
            return None
    
    def get_battery_percentage(self):
        """Get current battery percentage."""
        try:
            # Try multiple battery paths (BAT0, BAT1, etc.)
            for i in range(5):
                capacity_path = f'/sys/class/power_supply/BAT{i}/capacity'
                if os.path.exists(capacity_path):
                    with open(capacity_path, 'r') as f:
                        return f.read().strip() + '%'
        except Exception as e:
            logger.error(f"Error reading battery percentage: {e}")
        return "Unknown"
    
    def send_email_notification(self):
        """Send email notification that laptop is unplugged."""
        try:
            battery_level = self.get_battery_percentage()
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.config['email_from']
            msg['To'] = self.config['email_to']
            msg['Subject'] = '⚠️ Laptop Unplugged - Please Plug In'
            
            # Email body
            body = f"""
Hello,

This is an automated notification from your Power Monitor service.

⚡ Status: Your laptop is currently UNPLUGGED
🔋 Battery Level: {battery_level}
🕒 Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Please plug in your laptop to avoid battery drain.

---
This is an automated message from Power Monitor Service.
To stop this service, run: sudo systemctl stop power-monitor
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Send email using Gmail SMTP
            smtp_server = self.config.get('smtp_server', 'smtp.gmail.com')
            smtp_port = self.config.get('smtp_port', 587)
            use_ssl = self.config.get('use_ssl', smtp_port == 465)
            
            # Use SMTP_SSL for port 465, regular SMTP with STARTTLS for 587
            if use_ssl or smtp_port == 465:
                server = smtplib.SMTP_SSL(smtp_server, smtp_port, timeout=10)
            else:
                server = smtplib.SMTP(smtp_server, smtp_port, timeout=10)
            
            with server:
                if not use_ssl and smtp_port != 465:
                    server.starttls()
                server.login(self.config['email_from'], self.config['email_password'])
                server.send_message(msg)
            
            logger.info(f"Email notification sent to {self.config['email_to']}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email notification: {e}")
            return False
    
    def should_send_notification(self):
        """Check if enough time has passed since last notification."""
        current_time = time.time()
        if current_time - self.last_notification_time >= self.notification_interval:
            return True
        return False
    
    def run(self):
        """Main loop to monitor power status."""
        logger.info("Power Monitor Service started")
        logger.info(f"Monitoring power status every {self.check_interval} seconds")
        logger.info(f"Notification interval: {self.notification_interval / 60} minutes")
        
        while True:
            try:
                plugged_in = self.is_plugged_in()
                
                if plugged_in is None:
                    logger.warning("Unable to determine power status")
                elif plugged_in:
                    logger.debug("Laptop is plugged in")
                    # Reset notification timer when plugged in
                    self.last_notification_time = 0
                else:
                    logger.info("Laptop is NOT plugged in")
                    if self.should_send_notification():
                        if self.send_email_notification():
                            self.last_notification_time = time.time()
                    else:
                        time_until_next = self.notification_interval - (time.time() - self.last_notification_time)
                        logger.debug(f"Next notification in {time_until_next / 60:.1f} minutes")
                
                time.sleep(self.check_interval)
            
            except KeyboardInterrupt:
                logger.info("Power Monitor Service stopped by user")
                break
            except Exception as e:
                logger.error(f"Unexpected error in main loop: {e}")
                time.sleep(self.check_interval)

def main():
    """Entry point for the service."""
    try:
        monitor = PowerMonitor()
        monitor.run()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        exit(1)

if __name__ == '__main__':
    main()
