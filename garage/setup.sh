#!/usr/bin/env bash
# Garage Hub setup: turns a Raspberry Pi (Pi 5 + Touch Display 2, Raspberry Pi OS with desktop)
# into a touchscreen that always shows the Training Hub.
#
# Run on the Pi as your normal user (not sudo):
#   curl -sSL https://home-hub-web-hoegh-home.vercel.app/garage/setup.sh | bash
# Show a different page:
#   curl -sSL https://home-hub-web-hoegh-home.vercel.app/garage/setup.sh | bash -s -- "https://...your page..."
# Safe to run again (it just rewrites the same files).
set -euo pipefail

URL="${1:-https://home-hub-web-hoegh-home.vercel.app/}"
DIR="$HOME/garage-hub"

say() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }

if [ "$(id -u)" -eq 0 ]; then
  echo "Run this as your normal user, not with sudo."; exit 1
fi

say "Step 1 of 6: Updating the Pi (this can take 5-10 minutes)"
sudo apt-get update -y
sudo DEBIAN_FRONTEND=noninteractive apt-get full-upgrade -y

say "Step 2 of 6: Making sure the web browser is installed"
BROWSER="$(command -v chromium || command -v chromium-browser || true)"
if [ -z "$BROWSER" ]; then
  sudo apt-get install -y chromium || sudo apt-get install -y chromium-browser
  BROWSER="$(command -v chromium || command -v chromium-browser)"
fi
echo "Browser: $BROWSER"

say "Step 3 of 6: Remote access (so Dad's PC can see and fix the screen)"
sudo apt-get install -y rpi-connect || echo "(Raspberry Pi Connect not available; skipping. SSH still works.)"

say "Step 4 of 6: Log in automatically and blank the screen when idle"
sudo raspi-config nonint do_boot_behaviour B4 || true   # boot to desktop, auto-login
sudo raspi-config nonint do_blanking 0 || true          # screen sleeps when idle; a touch wakes it

say "Step 5 of 6: Open the Training Hub full screen at every start"
mkdir -p "$DIR" "$HOME/.config/autostart"
printf '%s\n' "$URL" > "$DIR/url.txt"
cat > "$DIR/start.sh" <<START
#!/usr/bin/env bash
# Started at login. Waits for Wi-Fi, then keeps the Training Hub open (restarts the browser if it closes).
URL="\$(cat "$DIR/url.txt")"
until curl -sfI --max-time 5 "\$URL" >/dev/null; do sleep 3; done
while true; do
  "$BROWSER" --kiosk "\$URL" \
    --noerrdialogs --disable-infobars --no-first-run \
    --disable-session-crashed-bubble --disable-features=Translate \
    --password-store=basic --disable-pinch --overscroll-history-navigation=0 \
    --ozone-platform-hint=auto
  sleep 5
done
START
chmod +x "$DIR/start.sh"
cat > "$HOME/.config/autostart/garage-hub.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=Garage Hub
Exec=$DIR/start.sh
X-GNOME-Autostart-enabled=true
DESK

say "Step 6 of 6: Fresh restart every night at 3:30 AM"
echo "30 3 * * * root /sbin/shutdown -r now" | sudo tee /etc/cron.d/garage-hub-reboot >/dev/null

say "All done! Showing: $URL"
echo "Restarting in 10 seconds. When it comes back, the Training Hub opens by itself."
echo "(Press Ctrl+C now to cancel the restart.)"
sleep 10
sudo reboot
