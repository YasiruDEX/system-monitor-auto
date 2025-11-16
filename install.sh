#!/bin/bash
# Installation script for Power Monitor Service

set -e

echo "================================================"
echo "  Power Monitor Service - Installation Script  "
echo "================================================"
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "❌ Error: This script must be run as root (use sudo)"
    exit 1
fi

# Define installation paths
INSTALL_DIR="/opt/power_monitor"
CONFIG_DIR="/etc/power_monitor"
SERVICE_FILE="/etc/systemd/system/power-monitor.service"
LOG_FILE="/var/log/power_monitor.log"

echo "📦 Installing Power Monitor Service..."
echo ""

# Create installation directory
echo "→ Creating installation directory: $INSTALL_DIR"
mkdir -p "$INSTALL_DIR"

# Copy the Python scripts
echo "→ Copying power monitor script..."
cp power_monitor.py "$INSTALL_DIR/"
chmod +x "$INSTALL_DIR/power_monitor.py"

echo "→ Copying system metrics script..."
cp system_metrics.py "$INSTALL_DIR/"
chmod +x "$INSTALL_DIR/system_metrics.py"

# Create config directory
echo "→ Creating configuration directory: $CONFIG_DIR"
mkdir -p "$CONFIG_DIR"

# Check if config file already exists
if [ -f "$CONFIG_DIR/config.json" ]; then
    echo "⚠️  Configuration file already exists at $CONFIG_DIR/config.json"
    read -p "   Do you want to overwrite it? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "   Keeping existing configuration file"
    else
        cp config.json "$CONFIG_DIR/" 2>/dev/null || echo "   Note: config.json not found in current directory"
    fi
else
    cp config.json "$CONFIG_DIR/" 2>/dev/null || echo "   Note: config.json not found, you'll need to create it manually"
fi

# Create log file with proper permissions
echo "→ Creating log files..."
touch "$LOG_FILE"
chmod 644 "$LOG_FILE"

touch /var/log/system_metrics.log
chmod 644 /var/log/system_metrics.log

# Copy systemd service files
echo "→ Installing systemd services..."
cp power-monitor.service "$SERVICE_FILE"
chmod 644 "$SERVICE_FILE"

cp system-metrics.service /etc/systemd/system/system-metrics.service
chmod 644 /etc/systemd/system/system-metrics.service

cp system-metrics.timer /etc/systemd/system/system-metrics.timer
chmod 644 /etc/systemd/system/system-metrics.timer

# Reload systemd daemon
echo "→ Reloading systemd daemon..."
systemctl daemon-reload

echo ""
echo "✅ Installation complete!"
echo ""
echo "================================================"
echo "  Services Installed"
echo "================================================"
echo ""
echo "1. Power Monitor Service (Unplugged Notifications)"
echo "   - Monitors power status continuously"
echo "   - Sends email every 30 min when unplugged"
echo ""
echo "2. System Metrics Service (Hardware Stats)"
echo "   - Collects CPU, GPU, memory, disk stats"
echo "   - Sends email report every 2 hours"
echo ""
echo "================================================"
echo "  Next Steps"
echo "================================================"
echo ""
echo "1. Edit the configuration file:"
echo "   sudo nano $CONFIG_DIR/config.json"
echo ""
echo "2. Add your email settings:"
echo "   - email_from: Your Gmail address"
echo "   - email_to: Recipient email address"
echo "   - email_password: Your Google App Password"
echo ""
echo "3. Enable the service to start on boot:"
echo "   sudo systemctl enable power-monitor"
echo "   sudo systemctl enable system-metrics.timer"
echo ""
echo "4. Start the services:"
echo "   sudo systemctl start power-monitor"
echo "   sudo systemctl start system-metrics.timer"
echo ""
echo "5. Check service status:"
echo "   sudo systemctl status power-monitor"
echo "   sudo systemctl status system-metrics.timer"
echo ""
echo "6. Test metrics collection now (optional):"
echo "   sudo systemctl start system-metrics.service"
echo ""
echo "7. View logs:"
echo "   sudo journalctl -u power-monitor -f"
echo "   sudo journalctl -u system-metrics -f"
echo "   or"
echo "   sudo tail -f $LOG_FILE"
echo "   sudo tail -f /var/log/system_metrics.log"
echo ""
echo "================================================"
echo ""
