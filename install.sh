#!/bin/bash
set -e

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Installing dependencies..."
sudo apt-get update -qq
sudo apt-get install -y python3-pygame desktop-file-utils

echo "Installing custom app icons..."
sudo mkdir -p /usr/share/icons/hicolor/24x24/apps
sudo mkdir -p /usr/share/icons/hicolor/64x64/apps
sudo cp "$APP_DIR/icon-24.png" /usr/share/icons/hicolor/24x24/apps/pocket-tank.png
sudo cp "$APP_DIR/icon-64.png" /usr/share/icons/hicolor/64x64/apps/pocket-tank.png
sudo gtk-update-icon-cache -f /usr/share/icons/hicolor 2>/dev/null || true

echo "Adding Pocket Tank to the Raspberry Pi Games menu..."
sudo tee /usr/share/applications/pocket-tank.desktop > /dev/null <<EOF
[Desktop Entry]
Version=1.0
Name=Pocket Tank
GenericName=Artillery Game
Comment=Touchscreen & Keyboard Tank Artillery Game
Exec=/usr/bin/python3 $APP_DIR/pocket_tank.py
Path=$APP_DIR
Icon=pocket-tank
Terminal=false
Type=Application
Categories=Game;ArcadeGame;
StartupNotify=true
EOF

chmod +x "$APP_DIR/pocket_tank.py"
sudo chmod 644 /usr/share/applications/pocket-tank.desktop

sudo update-desktop-database /usr/share/applications/ 2>/dev/null || true
lxpanelctl restart 2>/dev/null || true

echo "Done! Pocket Tank is now installed under Menu > Games."
