#!/bin/bash
set -e

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Installing dependencies..."
sudo apt-get update -qq
sudo apt-get install -y python3-pygame desktop-file-utils

echo "Generating app icon..."
SDL_VIDEODRIVER=dummy python3 -c "
import pygame
pygame.init()
s = pygame.Surface((64, 64), pygame.SRCALPHA)
pygame.draw.rect(s, (65, 165, 255), (10, 34, 44, 18))
pygame.draw.circle(s, (65, 165, 255), (32, 32), 12)
pygame.draw.line(s, (255, 255, 255), (32, 30), (54, 16), 5)
pygame.image.save(s, '$APP_DIR/icon.png')
"

echo "Adding Pocket Tank to the Raspberry Pi Games menu..."
sudo tee /usr/share/applications/pocket-tank.desktop > /dev/null <<EOF
[Desktop Entry]
Version=1.0
Name=Pocket Tank
GenericName=Artillery Game
Comment=Touchscreen & Keyboard Tank Artillery Game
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

sudo update-desktop-database /usr/share/applications/ 2>/dev/null || true
lxpanelctl restart 2>/dev/null || true

echo "Done! Pocket Tank is now installed under Menu > Games."
