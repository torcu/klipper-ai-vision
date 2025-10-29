# Klipper AI Vision

AI-powered 3D print failure detection for Klipper/Moonraker using Groq's vision models.

## Features

- 🤖 **AI Vision Analysis** - Uses Groq's LLaMA vision models to detect print failures
- 📱 **Telegram Notifications** - Instant alerts with photos when failures are detected
- ⚡ **Token Efficient** - Optimized prompts use minimal API tokens
- 🔄 **Automatic Monitoring** - Checks every 10 minutes during printing
- 🎛️ **Configurable Sensitivity** - Low, medium, or high detection levels
- 📸 **Local Image Capture** - No external image hosting required
- 🛑 **Auto Pause** - Optionally pause prints when failures are detected

## Detects These Failures

- **Spaghetti printing** (filament extruding into air)
- **Air printing** (no filament extruding while motors move)
- **Print detachment** from build plate
- **Layer shifts** and misalignment
- **Print collisions** and knocked over prints
- **Severe warping** and lifting
- **Blob formation** and clogs

## Installation

### Prerequisites

- Klipper with Moonraker
- Webcam accessible at `http://localhost/webcam/?action=snapshot`
- [Groq API key](https://console.groq.com/keys) (free tier available)
- Optional: Telegram bot for notifications

### Automatic Installation (Recommended)

Add this to your `moonraker.conf`:

```ini
[update_manager klipper_ai_vision]
type: git_repo
primary_branch: main
path: ~/klipper-ai-vision
origin: https://github.com/torcu/klipper-ai-vision.git
managed_services: moonraker
install_script: install.sh
```

Then run:
```bash
cd ~
git clone https://github.com/torcu/klipper-ai-vision.git
cd klipper-ai-vision
chmod +x install.sh
./install.sh
```

### Manual Installation

1. **Install the Moonraker component:**
```bash
cd ~
git clone https://github.com/torcu/klipper-ai-vision.git
sudo cp ~/klipper-ai-vision/vision_check.py /home/pi/moonraker/moonraker/components/
sudo chown pi:pi /home/pi/moonraker/moonraker/components/vision_check.py
```

2. **Install the G-code macros:**
```bash
cp ~/klipper-ai-vision/vision_check.cfg /home/pi/printer_data/config/
```

3. **Add to printer.cfg:**
```ini
[include vision_check.cfg]
```

4. **Configure moonraker.conf:**
```ini
[vision_check]
groq_api_key: your_groq_api_key_here
telegram_bot_token: your_telegram_bot_token_here  # Optional
telegram_chat_id: your_telegram_chat_id_here      # Optional
camera_url: http://localhost/webcam/?action=snapshot
enabled: True
sensitivity: medium
check_interval: 600  # 10 minutes
pause_on_failure: True
```

5. **Restart services:**
```bash
sudo systemctl restart moonraker
sudo systemctl restart klipper
```

## Configuration

### Required Settings

- `groq_api_key`: Get from [Groq Console](https://console.groq.com/keys)

### Optional Settings

- `telegram_bot_token`: Get from [@BotFather](https://t.me/botfather)
- `telegram_chat_id`: Get by messaging your bot and visiting `https://api.telegram.org/bot<token>/getUpdates`
- `camera_url`: Webcam snapshot URL (default works for most setups)
- `sensitivity`: `low`, `medium`, or `high` (default: medium)
- `check_interval`: Seconds between checks (default: 600 = 10 minutes)
- `pause_on_failure`: Pause print when failure detected (default: True)

### Sensitivity Levels

- **Low**: Only major failures (spaghetti, detachment, major shifts)
- **Medium**: Most common failures (recommended)
- **High**: Very strict, catches minor issues too

## Usage

### Manual Commands

```gcode
VISION_CHECK_NOW          # Take a check right now
VISION_CHECK_STATUS       # Show current settings
VISION_CHECK_START        # Start automatic checking
VISION_CHECK_STOP         # Stop automatic checking
VISION_TEST_TELEGRAM      # Test Telegram notifications
VISION_TEST_ANALYSIS      # Test AI analysis (debug)
VISION_SIMULATE_FAILURE   # Test failure workflow
```

### Automatic Operation

The system automatically:
1. Starts monitoring when you begin a print
2. Checks every 10 minutes during printing
3. Sends Telegram notifications for failures
4. Optionally pauses the print
5. Stops monitoring when print completes

### Token Usage

Optimized for minimal token consumption:
- **50 tokens per check** (vs 500+ in other implementations)
- **10-minute intervals** (vs 5-minute)
- **24-hour print**: ~7,200 tokens (fits in free tier)

## Troubleshooting

### Check Component Status
```bash
journalctl -u moonraker -f | grep vision
```

### Test API Connection
```gcode
VISION_TEST_ANALYSIS
```

### Common Issues

1. **Component not loading**: Check Moonraker logs, verify file placement
2. **API errors**: Verify Groq API key in moonraker.conf
3. **No Telegram**: Check bot token and chat ID
4. **Camera errors**: Verify camera_url setting

## API Costs

With default settings (10-minute intervals, 50 tokens per check):

| Print Duration | Token Usage | Groq Free Tier |
|---------------|-------------|-----------------|
| 4 hours       | ~1,200      | ✅ Well within  |
| 8 hours       | ~2,400      | ✅ Comfortable  |
| 24 hours      | ~7,200      | ✅ Fits         |

## Contributing

Pull requests welcome! Please:
1. Test thoroughly with real prints
2. Keep token usage minimal
3. Update documentation

## License

MIT License - see LICENSE file

## Credits

- Uses [Groq](https://groq.com/) vision models
- Inspired by [moonraker-timelapse](https://github.com/mainsail-crew/moonraker-timelapse)
- Built for the Klipper/Moonraker ecosystem