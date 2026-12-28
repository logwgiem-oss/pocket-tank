<div align="center">
  <img src="icon-64.png" alt="Pocket Tank Logo" width="80" height="80">
  <h1>Pocket Tank</h1>
  <p>A lightweight touchscreen and keyboard tank artillery game built for Raspberry Pi and Linux.</p>
</div>

---

## Features
- **Touchscreen & Keyboard Ready:** Large touch buttons (`L`, `R`, `A+`, `A-`, `FIRE`, `P+`, `P-`, `RST`) with press-and-hold support, plus full keyboard controls (`Arrow Keys` / `WASD`, `Space` to fire, `F11` for fullscreen).
- **Smart Moving AI:** Choose between **Easy**, **Normal**, and **Hard** difficulty modes on the Home Screen.
- **Wide Scrolling Battlefield:** Dynamic camera tracks your tank while aiming, follows shells in flight, and includes a top mini-radar and particle explosions.
- **Native Raspberry Pi Menu Integration:** Automatically installs under **Menu > Games > Pocket Tank** with crisp custom icons.
- **Any Screen Size:** Renders at native resolution so graphics stay sharp on everything from 3.5-inch touchscreens to full HDMI monitors.

---

## Quick Install on Raspberry Pi
Open a terminal on your Raspberry Pi and run:

```bash
git clone https://github.com/logwgiem-oss/pocket-tank.git ~/pocket-tank && bash ~/pocket-tank/install.sh
