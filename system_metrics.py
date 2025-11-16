#!/usr/bin/env python3
"""
System Metrics Monitor
Collects and emails system metrics including CPU, GPU, temperature, memory, and disk usage.
Enhanced with AI-powered summaries and HTML email templates.
"""

import os
import json
import logging
import smtplib
import subprocess
import requests
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import socket

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/var/log/system_metrics.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('SystemMetrics')

class SystemMetrics:
    def __init__(self, config_path='/etc/power_monitor/config.json'):
        """Initialize the system metrics collector."""
        self.config = self.load_config(config_path)
        self.hostname = socket.gethostname()
        
    def load_config(self, config_path):
        """Load configuration from JSON file."""
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
            
            required_fields = ['email_from', 'email_to', 'email_password']
            for field in required_fields:
                if field not in config:
                    raise ValueError(f"Missing required field: {field}")
            
            logger.info(f"Configuration loaded from {config_path}")
            return config
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            raise
    
    def run_command(self, command):
        """Run a shell command and return output."""
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.stdout.strip()
        except Exception as e:
            logger.error(f"Error running command '{command}': {e}")
            return None
    
    def get_top_processes(self):
        """Get top CPU and memory consuming processes."""
        try:
            # Top 10 CPU processes
            cpu_processes = self.run_command("ps aux --sort=-%cpu | head -11 | tail -10 | awk '{printf \"%-20s %5s%% %10s %s\\n\", $11, $3, $6, $2}'")
            
            # Top 10 Memory processes
            mem_processes = self.run_command("ps aux --sort=-%mem | head -11 | tail -10 | awk '{printf \"%-20s %5s%% %10s %s\\n\", $11, $4, $6, $2}'")
            
            return {
                'cpu': cpu_processes or 'N/A',
                'memory': mem_processes or 'N/A'
            }
        except Exception as e:
            logger.error(f"Error getting top processes: {e}")
            return {'cpu': 'Error', 'memory': 'Error'}
    
    def get_cpu_info(self):
        """Get CPU usage and information."""
        try:
            # CPU usage per core
            cpu_usage = self.run_command("top -bn1 | grep 'Cpu(s)' | awk '{print $2}' | cut -d'%' -f1")
            
            # CPU info
            cpu_model = self.run_command("lscpu | grep 'Model name' | cut -d':' -f2 | xargs")
            cpu_cores = self.run_command("nproc")
            
            # Per-core usage
            per_core_usage = self.run_command("mpstat -P ALL 1 1 | awk '/Average:/ && $2 ~ /[0-9]/ {print \"Core \" $2 \": \" 100-$NF \"%\"}'")
            
            if not per_core_usage:
                # Fallback if mpstat not available
                per_core_usage = "Install sysstat package for per-core stats"
            
            return {
                'model': cpu_model or 'Unknown',
                'cores': cpu_cores or 'Unknown',
                'usage': cpu_usage or 'Unknown',
                'per_core': per_core_usage
            }
        except Exception as e:
            logger.error(f"Error getting CPU info: {e}")
            return {'error': str(e)}
    
    def get_cpu_temperature(self):
        """Get CPU core temperatures."""
        try:
            temps = []
            
            # Try different temperature sources
            # Method 1: sensors command
            sensors_output = self.run_command("sensors 2>/dev/null | grep -E 'Core|Package|Tctl|temp1'")
            if sensors_output:
                return sensors_output
            
            # Method 2: thermal zones
            thermal_zones = []
            for i in range(10):
                temp_path = f"/sys/class/thermal/thermal_zone{i}/temp"
                type_path = f"/sys/class/thermal/thermal_zone{i}/type"
                
                if os.path.exists(temp_path):
                    try:
                        with open(temp_path, 'r') as f:
                            temp = int(f.read().strip()) / 1000.0
                        
                        zone_type = "Unknown"
                        if os.path.exists(type_path):
                            with open(type_path, 'r') as f:
                                zone_type = f.read().strip()
                        
                        thermal_zones.append(f"{zone_type}: {temp:.1f}°C")
                    except:
                        pass
            
            if thermal_zones:
                return '\n'.join(thermal_zones)
            
            return "Temperature sensors not available (install lm-sensors)"
        except Exception as e:
            logger.error(f"Error getting CPU temperature: {e}")
            return f"Error: {e}"
    
    def get_gpu_info(self):
        """Get GPU usage and temperature."""
        try:
            # Try NVIDIA GPU
            nvidia_smi = self.run_command("nvidia-smi --query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total --format=csv,noheader,nounits 2>/dev/null")
            
            if nvidia_smi:
                lines = nvidia_smi.split('\n')
                gpu_info = []
                for idx, line in enumerate(lines):
                    if line.strip():
                        parts = [p.strip() for p in line.split(',')]
                        if len(parts) >= 5:
                            gpu_info.append(
                                f"GPU {idx}: {parts[0]}\n"
                                f"  Usage: {parts[1]}%\n"
                                f"  Temperature: {parts[2]}°C\n"
                                f"  Memory: {parts[3]}MB / {parts[4]}MB"
                            )
                return '\n'.join(gpu_info) if gpu_info else "No NVIDIA GPU detected"
            
            # Try AMD GPU
            amd_gpu = self.run_command("radeontop -d - -l 1 2>/dev/null | head -1")
            if amd_gpu:
                return f"AMD GPU detected\n{amd_gpu}"
            
            # Try Intel GPU
            intel_gpu = self.run_command("intel_gpu_top -l -s 100 2>/dev/null | head -5")
            if intel_gpu:
                return f"Intel GPU detected\n{intel_gpu}"
            
            return "No dedicated GPU detected or tools not installed"
        except Exception as e:
            logger.error(f"Error getting GPU info: {e}")
            return f"Error: {e}"
    
    def get_memory_info(self):
        """Get memory usage information."""
        try:
            mem_info = self.run_command("free -h | awk '/^Mem:/ {print \"Total: \" $2 \", Used: \" $3 \", Free: \" $4 \", Available: \" $7}'")
            swap_info = self.run_command("free -h | awk '/^Swap:/ {print \"Total: \" $2 \", Used: \" $3 \", Free: \" $4}'")
            
            return f"Memory:\n  {mem_info}\n\nSwap:\n  {swap_info}"
        except Exception as e:
            logger.error(f"Error getting memory info: {e}")
            return f"Error: {e}"
    
    def get_disk_info(self):
        """Get disk usage information."""
        try:
            disk_info = self.run_command("df -h | awk 'NR==1 || /^\\/dev\\// {printf \"%-20s %10s %10s %10s %5s %s\\n\", $1, $2, $3, $4, $5, $6}'")
            return disk_info
        except Exception as e:
            logger.error(f"Error getting disk info: {e}")
            return f"Error: {e}"
    
    def get_network_info(self):
        """Get network usage information."""
        try:
            # Get active interfaces and their stats
            interfaces = self.run_command("ip -s link | awk '/^[0-9]+:/ {iface=$2} /RX:/ {getline; rx=$1; getline; getline; getline; tx=$1; if (rx > 0 || tx > 0) print iface, \"RX:\", rx, \"bytes, TX:\", tx, \"bytes\"}'")
            return interfaces if interfaces else "No network data available"
        except Exception as e:
            logger.error(f"Error getting network info: {e}")
            return f"Error: {e}"
    
    def get_uptime_info(self):
        """Get system uptime and load average."""
        try:
            uptime = self.run_command("uptime -p")
            load_avg = self.run_command("uptime | awk -F'load average:' '{print $2}'")
            return f"{uptime}\nLoad Average:{load_avg}"
        except Exception as e:
            logger.error(f"Error getting uptime: {e}")
            return f"Error: {e}"
    
    def get_power_info(self):
        """Get battery and power information."""
        try:
            # Check if on AC power
            ac_status = "Unknown"
            for ac_path in ['/sys/class/power_supply/AC/online', '/sys/class/power_supply/AC0/online', 
                           '/sys/class/power_supply/ACAD/online', '/sys/class/power_supply/ADP1/online']:
                if os.path.exists(ac_path):
                    with open(ac_path, 'r') as f:
                        ac_status = "Plugged In" if f.read().strip() == '1' else "On Battery"
                    break
            
            # Get battery info
            battery_info = []
            for i in range(5):
                bat_path = f"/sys/class/power_supply/BAT{i}"
                if os.path.exists(bat_path):
                    try:
                        capacity = open(f"{bat_path}/capacity", 'r').read().strip()
                        status = open(f"{bat_path}/status", 'r').read().strip()
                        battery_info.append(f"BAT{i}: {capacity}% ({status})")
                    except:
                        pass
            
            battery_str = '\n  '.join(battery_info) if battery_info else "No battery detected"
            return f"AC Power: {ac_status}\nBattery:\n  {battery_str}"
        except Exception as e:
            logger.error(f"Error getting power info: {e}")
            return f"Error: {e}"
    
    def collect_all_metrics(self):
        """Collect all system metrics."""
        logger.info("Collecting system metrics...")
        
        metrics = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'hostname': self.hostname,
            'cpu': self.get_cpu_info(),
            'cpu_temp': self.get_cpu_temperature(),
            'gpu': self.get_gpu_info(),
            'memory': self.get_memory_info(),
            'disk': self.get_disk_info(),
            'network': self.get_network_info(),
            'uptime': self.get_uptime_info(),
            'power': self.get_power_info(),
            'top_processes': self.get_top_processes()
        }
        
        return metrics
    
    def generate_ai_summary(self, metrics):
        """Generate AI-powered summary using Groq API."""
        try:
            api_key = self.config.get('groq_api_key')
            if not api_key:
                logger.warning("Groq API key not configured, skipping AI summary")
                return "AI summary not available (API key not configured)"
            
            # Prepare metrics summary for AI
            cpu = metrics['cpu']
            prompt = f"""Analyze these system metrics and provide a concise, professional 2-3 sentence executive summary focusing on overall system health, notable issues, and recommendations:

Hostname: {metrics['hostname']}
CPU: {cpu.get('model', 'Unknown')} - {cpu.get('cores', 'Unknown')} cores at {cpu.get('usage', 'Unknown')}% usage
Temperature: {metrics['cpu_temp'][:100] if metrics['cpu_temp'] else 'N/A'}
GPU: {metrics['gpu'][:150] if metrics['gpu'] else 'N/A'}
Memory: {metrics['memory'][:100] if metrics['memory'] else 'N/A'}
Power: {metrics['power'][:100] if metrics['power'] else 'N/A'}
Uptime: {metrics['uptime'][:100] if metrics['uptime'] else 'N/A'}

Provide a brief, actionable summary."""

            headers = {
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json'
            }
            
            payload = {
                'model': 'Llama-3.3-70b-Versatile',
                'messages': [
                    {
                        'role': 'user',
                        'content': prompt
                    }
                ],
                'temperature': 0.7,
                'max_tokens': 200
            }
            
            response = requests.post(
                'https://api.groq.com/openai/v1/chat/completions',
                headers=headers,
                json=payload,
                timeout=15
            )
            
            if response.status_code == 200:
                result = response.json()
                summary = result['choices'][0]['message']['content'].strip()
                logger.info("AI summary generated successfully")
                return summary
            else:
                logger.error(f"Groq API error: {response.status_code} - {response.text}")
                return "AI summary unavailable (API error)"
        
        except Exception as e:
            logger.error(f"Error generating AI summary: {e}")
            return "AI summary unavailable (error occurred)"
    
    def format_metrics_html(self, metrics, ai_summary):
        """Format metrics into beautiful HTML email."""
        cpu = metrics['cpu']
        processes = metrics['top_processes']
        
        # Determine status colors
        cpu_usage = cpu.get('usage', '0')
        try:
            cpu_pct = float(cpu_usage)
            cpu_color = '#22c55e' if cpu_pct < 60 else '#f59e0b' if cpu_pct < 80 else '#ef4444'
        except:
            cpu_color = '#6b7280'
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            line-height: 1.6;
            color: #1f2937;
            background-color: #f9fafb;
            margin: 0;
            padding: 20px;
        }}
        .container {{
            max-width: 800px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            overflow: hidden;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }}
        .header h1 {{
            margin: 0;
            font-size: 28px;
            font-weight: 600;
        }}
        .header p {{
            margin: 10px 0 0 0;
            opacity: 0.9;
            font-size: 14px;
        }}
        .summary {{
            background: #f0f9ff;
            border-left: 4px solid #3b82f6;
            padding: 20px;
            margin: 20px;
            border-radius: 8px;
        }}
        .summary h2 {{
            margin: 0 0 10px 0;
            color: #1e40af;
            font-size: 18px;
            display: flex;
            align-items: center;
        }}
        .summary h2::before {{
            content: "🤖";
            margin-right: 8px;
        }}
        .summary p {{
            margin: 0;
            color: #1f2937;
            font-size: 15px;
        }}
        .section {{
            padding: 20px;
            border-bottom: 1px solid #e5e7eb;
        }}
        .section:last-child {{
            border-bottom: none;
        }}
        .section h3 {{
            margin: 0 0 15px 0;
            color: #374151;
            font-size: 18px;
            font-weight: 600;
            display: flex;
            align-items: center;
        }}
        .metric-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 15px;
        }}
        .metric-card {{
            background: #f9fafb;
            padding: 15px;
            border-radius: 8px;
            border: 1px solid #e5e7eb;
        }}
        .metric-label {{
            font-size: 12px;
            color: #6b7280;
            text-transform: uppercase;
            font-weight: 600;
            margin-bottom: 5px;
        }}
        .metric-value {{
            font-size: 24px;
            font-weight: 700;
            color: #1f2937;
        }}
        .metric-unit {{
            font-size: 14px;
            color: #6b7280;
            margin-left: 2px;
        }}
        .detail-box {{
            background: #f9fafb;
            padding: 15px;
            border-radius: 8px;
            font-family: 'Courier New', monospace;
            font-size: 13px;
            overflow-x: auto;
            white-space: pre-wrap;
            border: 1px solid #e5e7eb;
        }}
        .process-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
            font-family: 'Courier New', monospace;
        }}
        .process-table th {{
            background: #f3f4f6;
            padding: 10px;
            text-align: left;
            font-weight: 600;
            border-bottom: 2px solid #d1d5db;
        }}
        .process-table td {{
            padding: 8px 10px;
            border-bottom: 1px solid #e5e7eb;
        }}
        .footer {{
            background: #f3f4f6;
            padding: 20px;
            text-align: center;
            font-size: 13px;
            color: #6b7280;
        }}
        .badge {{
            display: inline-block;
            padding: 4px 12px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 600;
            margin-right: 8px;
        }}
        .badge-success {{
            background: #d1fae5;
            color: #065f46;
        }}
        .badge-warning {{
            background: #fef3c7;
            color: #92400e;
        }}
        .badge-danger {{
            background: #fee2e2;
            color: #991b1b;
        }}
        .icon {{
            margin-right: 8px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 System Metrics Report</h1>
            <p>{metrics['hostname']} • {metrics['timestamp']}</p>
        </div>
        
        <div class="summary">
            <h2>AI-Powered Summary</h2>
            <p>{ai_summary}</p>
        </div>
        
        <div class="section">
            <h3><span class="icon">💻</span>CPU & Performance</h3>
            <div class="metric-grid">
                <div class="metric-card">
                    <div class="metric-label">CPU Usage</div>
                    <div class="metric-value" style="color: {cpu_color};">{cpu.get('usage', 'N/A')}<span class="metric-unit">%</span></div>
                </div>
                <div class="metric-card">
                    <div class="metric-label">CPU Cores</div>
                    <div class="metric-value">{cpu.get('cores', 'N/A')}<span class="metric-unit">cores</span></div>
                </div>
            </div>
            <div class="metric-label" style="margin-bottom: 8px;">CPU Model:</div>
            <div style="color: #4b5563; font-size: 14px; margin-bottom: 15px;">{cpu.get('model', 'Unknown')}</div>
            
            <div class="metric-label" style="margin-bottom: 8px;">Per-Core Usage:</div>
            <div class="detail-box">{cpu.get('per_core', 'N/A')}</div>
        </div>
        
        <div class="section">
            <h3><span class="icon">🌡️</span>Temperature</h3>
            <div class="detail-box">{metrics['cpu_temp']}</div>
        </div>
        
        <div class="section">
            <h3><span class="icon">🎮</span>GPU Information</h3>
            <div class="detail-box">{metrics['gpu']}</div>
        </div>
        
        <div class="section">
            <h3><span class="icon">💾</span>Memory Usage</h3>
            <div class="detail-box">{metrics['memory']}</div>
        </div>
        
        <div class="section">
            <h3><span class="icon">💽</span>Disk Usage</h3>
            <div class="detail-box">{metrics['disk']}</div>
        </div>
        
        <div class="section">
            <h3><span class="icon">⚡</span>Power Status</h3>
            <div class="detail-box">{metrics['power']}</div>
        </div>
        
        <div class="section">
            <h3><span class="icon">⏱️</span>System Uptime</h3>
            <div class="detail-box">{metrics['uptime']}</div>
        </div>
        
        <div class="section">
            <h3><span class="icon">⚙️</span>Top CPU Processes</h3>
            <div class="detail-box">{processes['cpu']}</div>
        </div>
        
        <div class="section">
            <h3><span class="icon">📦</span>Top Memory Processes</h3>
            <div class="detail-box">{processes['memory']}</div>
        </div>
        
        <div class="footer">
            <p><strong>System Metrics Monitor</strong></p>
            <p>Next report in 2 hours • Automated monitoring service</p>
            <p style="margin-top: 10px; font-size: 12px;">To stop: <code>sudo systemctl stop system-metrics.timer</code></p>
        </div>
    </div>
</body>
</html>
"""
        return html
    
    def send_metrics_email(self, metrics):
        """Send metrics via email with HTML formatting."""
        try:
            # Generate AI summary
            ai_summary = self.generate_ai_summary(metrics)
            
            msg = MIMEMultipart('alternative')
            msg['From'] = self.config['email_from']
            msg['To'] = self.config['email_to']
            msg['Subject'] = f'📊 System Metrics Report - {self.hostname} - {datetime.now().strftime("%Y-%m-%d %H:%M")}'
            
            # Generate HTML body
            html_body = self.format_metrics_html(metrics, ai_summary)
            
            # Attach HTML version
            msg.attach(MIMEText(html_body, 'html'))
            
            # Send email
            smtp_server = self.config.get('smtp_server', 'smtp.gmail.com')
            smtp_port = self.config.get('smtp_port', 587)
            use_ssl = self.config.get('use_ssl', smtp_port == 465)
            
            if use_ssl or smtp_port == 465:
                server = smtplib.SMTP_SSL(smtp_server, smtp_port, timeout=10)
            else:
                server = smtplib.SMTP(smtp_server, smtp_port, timeout=10)
            
            with server:
                if not use_ssl and smtp_port != 465:
                    server.starttls()
                server.login(self.config['email_from'], self.config['email_password'])
                server.send_message(msg)
            
            logger.info(f"Metrics email sent to {self.config['email_to']}")
            return True
        except Exception as e:
            logger.error(f"Failed to send metrics email: {e}")
            return False
    
    def run(self):
        """Collect and send metrics."""
        try:
            logger.info("Starting system metrics collection...")
            metrics = self.collect_all_metrics()
            self.send_metrics_email(metrics)
            logger.info("Metrics collection and email completed successfully")
        except Exception as e:
            logger.error(f"Error in metrics collection: {e}")
            raise

def main():
    """Entry point for the metrics service."""
    try:
        monitor = SystemMetrics()
        monitor.run()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        exit(1)

if __name__ == '__main__':
    main()
