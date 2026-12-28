#!/bin/bash
set -e

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Removing Pocket Tank from the Games menu..."
sudo rm -f /usr/share/applications/pocket-tank.desktop
sudo update-desktop-database /usr/share/applications/ 2>/dev/null || true
lxpanelctl restart 2>/dev/null || true

echo "Removing game files..."
rm -rf "$APP_DIR"

echo "Pocket Tank has been completely uninstalled."
