#!/bin/bash
set -e

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Removing Pocket Tank from the Games menu..."
sudo rm -f /usr/share/applications/pocket-tank.desktop
sudo rm -f /usr/share/icons/hicolor/24x24/apps/pocket-tank.png
sudo rm -f /usr/share/icons/hicolor/64x64/apps/pocket-tank.png
sudo gtk-update-icon-cache -f /usr/share/icons/hicolor 2>/dev/null || true
sudo update-desktop-database /usr/share/applications/ 2>/dev/null || true
lxpanelctl restart 2>/dev/null || true

echo "Removing game files..."
rm -rf "$APP_DIR"

echo "Pocket Tank has been completely uninstalled."
