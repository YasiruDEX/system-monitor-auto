# Power Monitor Service

A background service that monitors your laptop's power status and sends email notifications when it's not plugged in.

## Features

- 🔌 Monitors laptop power/charging status continuously
- 📧 Sends email notifications via Gmail when unplugged
- ⏰ Sends reminders every 30 minutes while unplugged
- 🔋 Includes battery percentage in notifications
- 🚀 Runs as a systemd service (starts automatically on boot)
- 📝 Comprehensive logging for troubleshooting

## Requirements

- Linux system with systemd
- Python 3.6 or higher
- Gmail account with App Password enabled
- Root/sudo access for installation

## Setup Instructions

### 1. Enable Google App Password

Before installing the service, you need to create a Google App Password:

1. Go to your Google Account settings: https://myaccount.google.com/
2. Navigate to **Security** → **2-Step Verification** (enable it if not already)
3. Scroll down and click on **App passwords**
4. Select **Mail** and **Other (Custom name)**
5. Enter "Power Monitor" as the name
6. Click **Generate**
7. Copy the 16-character password (save it for configuration)

### 2. Install the Service

```bash
# Navigate to the server-scripts directory
cd /home/yasiru/server-scripts

# Make the installation script executable
chmod +x install.sh

# Run the installation script with sudo
sudo ./install.sh
```

### 3. Configure Email Settings

Edit the configuration file with your email details:

```bash
sudo nano /etc/power_monitor/config.json
```

Update the following fields:

```json
{
  "email_from": "your-email@gmail.com",
  "email_to": "recipient@example.com",
  "email_password": "your-google-app-password",
  "smtp_server": "smtp.gmail.com",
  "smtp_port": 587
}
```

**Important:** Use the 16-character Google App Password (without spaces), not your regular Gmail password.

### 4. Start the Service

```bash
# Enable the service to start on boot
sudo systemctl enable power-monitor

# Start the service now
sudo systemctl start power-monitor

# Check if the service is running
sudo systemctl status power-monitor
```

## Usage

### Check Service Status

```bash
sudo systemctl status power-monitor
```

### View Live Logs

```bash
# Using journalctl (recommended)
sudo journalctl -u power-monitor -f

# Or view the log file directly
sudo tail -f /var/log/power_monitor.log
```

### Stop the Service

```bash
sudo systemctl stop power-monitor
```

### Restart the Service

```bash
sudo systemctl restart power-monitor
```

### Disable Auto-Start on Boot

```bash
sudo systemctl disable power-monitor
```

## How It Works

1. The service checks the laptop's power status every **60 seconds**
2. When the laptop is **unplugged**, it waits for the notification interval
3. After **30 minutes** of being unplugged, it sends an email notification
4. It continues sending notifications every **30 minutes** until the laptop is plugged back in
5. When plugged in, the notification timer resets

## Troubleshooting

### Service won't start

Check the logs for errors:
```bash
sudo journalctl -u power-monitor -n 50
```

### Email not sending

1. Verify your Google App Password is correct
2. Check if 2-Step Verification is enabled on your Google account
3. Ensure the configuration file has the correct email addresses
4. Check the logs for SMTP errors

### Configuration file errors

Verify the JSON syntax is correct:
```bash
sudo cat /etc/power_monitor/config.json
python3 -m json.tool /etc/power_monitor/config.json
```

### Power status not detected

The service checks multiple paths for power status. If your system uses a different path, check:
```bash
ls -la /sys/class/power_supply/
cat /sys/class/power_supply/*/online
cat /sys/class/power_supply/BAT*/status
```

## Customization

### Change Notification Interval

Edit the Python script:
```bash
sudo nano /opt/power_monitor/power_monitor.py
```

Find this line and change the value (in seconds):
```python
self.notification_interval = 30 * 60  # 30 minutes in seconds
```

For example, to change to 15 minutes:
```python
self.notification_interval = 15 * 60  # 15 minutes in seconds
```

Then restart the service:
```bash
sudo systemctl restart power-monitor
```

### Change Check Interval

In the same file, modify:
```python
self.check_interval = 60  # Check every minute
```

## Uninstallation

To remove the service:

```bash
# Stop and disable the service
sudo systemctl stop power-monitor
sudo systemctl disable power-monitor

# Remove files
sudo rm /etc/systemd/system/power-monitor.service
sudo rm -rf /opt/power_monitor
sudo rm -rf /etc/power_monitor
sudo rm /var/log/power_monitor.log

# Reload systemd
sudo systemctl daemon-reload
```

## Files and Locations

- **Service script:** `/opt/power_monitor/power_monitor.py`
- **Configuration:** `/etc/power_monitor/config.json`
- **Systemd service:** `/etc/systemd/system/power-monitor.service`
- **Log file:** `/var/log/power_monitor.log`

## Security Notes

- The configuration file contains your email password - ensure it has appropriate permissions
- The service runs as root to access power supply information
- Network access is required for sending emails

## License

MIT License - Feel free to modify and distribute as needed.

## Support

For issues or questions:
1. Check the logs: `sudo journalctl -u power-monitor -f`
2. Verify configuration: `sudo cat /etc/power_monitor/config.json`
3. Test power status detection: `cat /sys/class/power_supply/AC/online`

---

**Note:** This service is designed for Linux systems with systemd. It has been tested on Ubuntu/Debian-based distributions.
