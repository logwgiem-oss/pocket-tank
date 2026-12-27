#!/bin/bash
set -e

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Installing Pygame..."
sudo apt-get update -qq
sudo apt-get install -y python3-pygame desktop-file-utils

echo "Generating app icon..."
python3 -c "
import pygame
pygame.init()
s = pygame.Surface((64, 64), pygame.SRCALPHA)
pygame.draw.rect(s, (65, 165, 255), (10, 34, 44, 18), border_radius=4)
pygame.draw.circle(s, (65, 165, 255), (32, 32), 12)
pygame.draw.line(s, (255, 255, 255), (32, 30), (54, 16), 5)
pygame.image.save(s, '$APP_DIR/icon.png')
"

echo "Registering Tank Game in the Games tab..."
sudo tee /usr/share/applications/pocket-tank.desktop > /dev/null <<EOF
[Desktop Entry]
Version=1.0
Name=Tank Game
GenericName=Artillery Game
Comment=Touchscreen Tank Artillery Game
Exec=/usr/bin/python3 $APP_DIR/pocket_tank.py
Path=$APP_DIR
Icon=$APP_DIR/icon.png
Terminal=false
Type=Application
Categories=Game;ArcadeGame;
StartupNotify=true
EOF

chmod +x "$APP_DIR/pocket_tank.py"
sudo chmod 644 /usr/share/applications/pocket-tank.desktop

sudo update-desktop-database /usr/share/applications/ || true
lxpanelctl restart 2>/dev/null || true

echo "Installed! Open Raspberry Pi Menu > Games > Tank Game."
