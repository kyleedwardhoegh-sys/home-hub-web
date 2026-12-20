#!/usr/bin/env bash
# Hub Menu setup (Screen Quest, 2026-12-19): a big-button touch menu that opens at every start-up.
# Home Hub, Light Quest, Code Drop, Light settings, Screen Quest, Desktop, Turn off. Nothing is locked:
# the Pi keeps working for the Light Quest, coding, a TV and a keyboard.
# Run on the Pi as your normal user (not sudo):
#   curl -sSL https://home-hub-web-hoegh-home.vercel.app/hub/screens/setup.sh | bash
# Safe to run again. To remove: rm ~/.config/autostart/hub-menu.desktop
set -euo pipefail
SITE="https://home-hub-web-hoegh-home.vercel.app"
DIR="$HOME/hub-menu"
say() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }

if [ "$(id -u)" -eq 0 ]; then echo "Run this as your normal user, not with sudo."; exit 1; fi

say "Step 1 of 4: Checking the parts the menu needs"
if ! python3 -c "import tkinter" 2>/dev/null; then sudo apt-get install -y python3-tk; fi
sudo timedatectl set-timezone America/Chicago || true   # Pi came set to UTC (Kyle 2026-12-20)
command -v chromium >/dev/null || command -v chromium-browser >/dev/null || sudo apt-get install -y chromium

say "Step 2 of 4: Downloading the Hub Menu"
mkdir -p "$DIR" "$HOME/.config/autostart" "$HOME/Desktop"
curl -sSfL "$SITE/hub/screens/menu.py" -o "$DIR/menu.py"
cat > "$DIR/start.sh" <<START
#!/usr/bin/env bash
# Grabs the newest menu from the hub (if the WiFi is up), then opens it.
for i in 1 2 3 4 5 6; do
  if curl -sSfL --max-time 8 "$SITE/hub/screens/menu.py" -o "$DIR/menu.new"; then mv "$DIR/menu.new" "$DIR/menu.py"; break; fi
  sleep 3
done
exec python3 "$DIR/menu.py"
START
chmod +x "$DIR/start.sh"

say "Step 3 of 4: Open the menu at every start-up, plus a Desktop icon"
cat > "$HOME/.config/autostart/hub-menu.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=Hub Menu
Exec=$DIR/start.sh
X-GNOME-Autostart-enabled=true
DESK
cat > "$HOME/Desktop/Hub Menu.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=Hub Menu
Icon=start-here
Terminal=false
Exec=$DIR/start.sh
DESK
chmod +x "$HOME/Desktop/Hub Menu.desktop"

say "Step 4 of 4: Opening the Hub Menu now"
nohup "$DIR/start.sh" >/dev/null 2>&1 &
echo "Done! The Hub Menu opens by itself every time the Pi starts."
echo "Closed it? Double-tap the 'Hub Menu' icon on the desktop."
