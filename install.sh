#!/bin/bash

# Klipper AI Vision Installation Script

set -e

echo "Installing Klipper AI Vision..."

# Check if running as correct user
if [ "$USER" != "pi" ]; then
    echo "Warning: This script should typically be run as user 'pi'"
fi

# Create directories if they don't exist
echo "Creating directories..."
sudo mkdir -p /home/pi/moonraker/moonraker/components
sudo mkdir -p /home/pi/printer_data/config

# Install the Moonraker component
echo "Installing Moonraker component..."
sudo cp vision_check.py /home/pi/moonraker/moonraker/components/
sudo chown pi:pi /home/pi/moonraker/moonraker/components/vision_check.py

# Install G-code macros
echo "Installing G-code macros..."
cp vision_check.cfg /home/pi/printer_data/config/
chown pi:pi /home/pi/printer_data/config/vision_check.cfg

# Check if vision_check.cfg is already included in printer.cfg
if ! grep -q "vision_check.cfg" /home/pi/printer_data/config/printer.cfg; then
    echo "Adding vision_check.cfg to printer.cfg..."
    echo "" >> /home/pi/printer_data/config/printer.cfg
    echo "[include vision_check.cfg]" >> /home/pi/printer_data/config/printer.cfg
else
    echo "vision_check.cfg already included in printer.cfg"
fi

echo ""
echo "Installation complete!"
echo ""
echo "Next steps:"
echo "1. Add the [vision_check] section to your moonraker.conf (see README.md)"
echo "2. Restart Moonraker and Klipper:"
echo "   sudo systemctl restart moonraker"
echo "   sudo systemctl restart klipper"
echo "3. Test with: VISION_CHECK_NOW"
echo ""
echo "See README.md for configuration details."