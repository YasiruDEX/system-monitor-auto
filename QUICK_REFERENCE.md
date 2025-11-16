# Enhanced System Monitoring - Quick Reference

## Services Overview

### 1. Power Monitor Service
- **Purpose**: Monitors laptop power status
- **Frequency**: Checks every 60 seconds
- **Notification**: Emails every 30 minutes when unplugged
- **Status**: `sudo systemctl status power-monitor`

### 2. System Metrics Service (AI-Enhanced)
- **Purpose**: Comprehensive system health monitoring
- **Frequency**: Every 2 hours
- **Features**:
  - ✅ AI-powered executive summary (Groq API)
  - ✅ Beautiful HTML email template
  - ✅ CPU/GPU usage and temperatures
  - ✅ Memory and disk statistics
  - ✅ Top 10 CPU-consuming processes
  - ✅ Top 10 memory-consuming processes
  - ✅ Power status and battery info
- **Status**: `sudo systemctl status system-metrics.timer`

## Quick Commands

### Test Services Immediately
```bash
# Send power notification now (if unplugged)
sudo systemctl restart power-monitor

# Send metrics report now
sudo systemctl start system-metrics.service
```

### View Logs
```bash
# Power monitor logs
sudo journalctl -u power-monitor -f

# Metrics logs
sudo journalctl -u system-metrics -f

# Check for AI summary generation
sudo journalctl -u system-metrics | grep "AI summary"
```

### Service Management
```bash
# Stop services
sudo systemctl stop power-monitor
sudo systemctl stop system-metrics.timer

# Start services
sudo systemctl start power-monitor
sudo systemctl start system-metrics.timer

# Restart after config changes
sudo systemctl restart power-monitor
sudo systemctl restart system-metrics.timer
```

## Configuration File

**Location**: `/etc/power_monitor/config.json`

**Edit**: `sudo nano /etc/power_monitor/config.json`

**Required Fields**:
```json
{
    "email_from": "your-email@gmail.com",
    "email_to": "recipient@gmail.com",
    "email_password": "google-app-password",
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 465,
    "groq_api_key": "your-groq-api-key"
}
```

**Note**: Groq API key is securely stored in config file (root-only access).

## Update Scripts After Changes

```bash
# After editing scripts in ~/server-scripts
cd ~/server-scripts

# Deploy power monitor
sudo cp power_monitor.py /opt/power_monitor/
sudo systemctl restart power-monitor

# Deploy metrics monitor
sudo cp system_metrics.py /opt/power_monitor/
sudo systemctl restart system-metrics.timer

# Deploy config
sudo cp config.json /etc/power_monitor/
```

## Email Features

### Power Monitor Email
- Plain text notification
- Battery percentage
- Timestamp
- Reminder to plug in

### System Metrics Email (Enhanced)
- 🎨 Beautiful HTML design
- 🤖 AI-generated executive summary
- 📊 Visual metric cards with color coding
- ⚙️ Top 10 CPU processes
- 📦 Top 10 memory processes
- 🌡️ Temperature monitoring
- 💾 Memory/disk usage charts
- ⚡ Power status
- 📱 Mobile-responsive design

## Troubleshooting

### No AI Summary?
Check Groq API key:
```bash
sudo cat /etc/power_monitor/config.json | grep groq_api_key
```

### Email not HTML?
Ensure your email client supports HTML (Gmail, Outlook, etc.)

### Missing Dependencies?
Install required packages:
```bash
sudo apt install python3-requests
```

### Permission Issues?
Fix log file permissions:
```bash
sudo chmod 644 /var/log/power_monitor.log
sudo chmod 644 /var/log/system_metrics.log
```

## Security Notes

- Config file is stored at `/etc/power_monitor/config.json`
- Only root can read/write (chmod 600)
- API keys are never logged
- Email password uses Google App Password (not your real password)

## Next Report Schedule

Check when next report will be sent:
```bash
systemctl list-timers system-metrics.timer
```

## Uninstall

```bash
sudo systemctl stop power-monitor system-metrics.timer
sudo systemctl disable power-monitor system-metrics.timer
sudo rm /etc/systemd/system/power-monitor.service
sudo rm /etc/systemd/system/system-metrics.service
sudo rm /etc/systemd/system/system-metrics.timer
sudo rm -rf /opt/power_monitor
sudo rm -rf /etc/power_monitor
sudo systemctl daemon-reload
```
