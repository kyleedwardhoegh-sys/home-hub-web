#!/usr/bin/env python3
# Hub Menu: big-button touch launcher for the Pi touchscreen (Screen Quest, Kyle 2026-12-19).
# One Pi does everything: Home Hub, Light Quest, coding. Installed by hub/screens/setup.sh into ~/hub-menu/
# and started at login; start.sh pulls the newest copy of this file from the hub each time.
# Plain text on the tiles (no emoji): Tk on the Pi can't be trusted to draw color emoji.
import os, shutil, subprocess, threading, time, tkinter as tk
from tkinter import messagebox

VERSION = "2026-12-23"
SITE = "https://home-hub-web-hoegh-home.vercel.app"
LIGHTS_CMD = "wget -qO- home-hub-web-hoegh-home.vercel.app/auto.py | python3"
BROWSER = shutil.which("chromium-browser") or shutil.which("chromium") or "x-www-browser"
TERMINAL = shutil.which("lxterminal") or shutil.which("x-terminal-emulator") or "lxterminal"

ZOOM = []  # filled in by main() on the 10.1" touchscreen


def web(url):
    # --app = its own window with a close X (touch-friendly way back to this menu), no address bar.
    subprocess.Popen([BROWSER, "--app=" + url, *ZOOM, "--start-maximized", "--no-first-run", "--password-store=basic",
                      "--disable-features=Translate", "--overscroll-history-navigation=0"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def term(cmd):
    subprocess.Popen([TERMINAL, "-e", "bash", "-c", cmd + "; echo; read -p 'Press Enter to close'"])


# ---------- FIND THE LIGHTS (works on any WiFi: home, Grandpa's, anywhere) ----------
def find_lights(first="192.168.40.79"):
    """Try the last address that worked, then look for a WLED controller on this WiFi."""
    import json, os, socket, urllib.request
    from concurrent.futures import ThreadPoolExecutor
    memo = os.path.expanduser("~/.lights_address")     # remembers where the lights were last time

    def check(ip, wait=1.5):
        try:
            info = json.load(urllib.request.urlopen("http://" + ip + "/json/info", timeout=wait))
            return (ip, info.get("name", "")) if "leds" in info and "ver" in info else None
        except Exception:
            return None

    tries = [first]
    try:
        tries.insert(0, open(memo).read().strip())
    except OSError:
        pass
    found = None
    for ip in dict.fromkeys(tries):
        found = found or (ip and check(ip, 3))
    if not found:
        print("Looking for the lights on this WiFi...")
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))                 # sends nothing; just asks "what's my address?"
            net = s.getsockname()[0].rsplit(".", 1)[0]
            s.close()
            with ThreadPoolExecutor(64) as pool:
                hits = [h for h in pool.map(check, [net + "." + str(n) for n in range(1, 255)]) if h]
            hits.sort(key=lambda h: h[1] != "New lights")   # ours first, if there are two controllers
            found = hits[0] if hits else None
        except OSError:
            pass
    if not found:
        print("Can't find the lights. Are they plugged in, and on the same WiFi as this Pi?")
        return "http://" + first
    print("Found the lights at " + found[0])
    try:
        with open(memo, "w") as f:
            f.write(found[0])
    except OSError:
        pass
    return "http://" + found[0]

def light_settings():
    # In the background, so the menu doesn't freeze while it looks around a new WiFi.
    threading.Thread(target=lambda: web(find_lights() + "/"), daemon=True).start()


def power(what):
    word = "turn off" if what == "off" else "restart"
    if messagebox.askyesno("Hub Menu", f"Really {word} the Pi?\n\n(Turn it off before unplugging the power.)"):
        subprocess.Popen(["sudo", "shutdown", "-h" if what == "off" else "-r", "now"])


TILES = [  # (title, small text, color, action)
    ("Home Hub", "Training, stars, timer", "#3aa0ff", lambda: web(SITE + "/hub/")),
    ("Light Quest", "Start AUTO MODE", "#9b4dff", lambda: term(LIGHTS_CMD)),
    ("Code Drop", "Latest code from Claude", "#ff9f0a", lambda: web(SITE + "/hub/lights/code.html")),
    ("Light settings", "WLED controls", "#ffd60a", light_settings),
    ("Screen Quest", "Our build adventure", "#30d158", lambda: web(SITE + "/hub/screens/")),
    ("Desktop", "Close this menu", "#8e8e93", None),  # None = quit; the Hub Menu icon brings it back
]


def main():
    root = tk.Tk()
    root.title("Hub Menu")
    root.configure(bg="#0b0d12")
    try:
        root.attributes("-zoomed", True)
    except tk.TclError:
        root.geometry("720x1280")
    W, H = root.winfo_screenwidth(), root.winfo_screenheight()
    if (W, H) in ((1200, 1920), (1920, 1200)):
        # 224 pixels per inch: at 100% the hub's buttons are half the size they are in the kitchen (2026-12-23).
        ZOOM.append("--force-device-scale-factor=1.65")
    big = max(22, min(W, H) // 18)

    top = tk.Frame(root, bg="#0b0d12")
    top.pack(fill="x", padx=24, pady=(20, 6))
    clock = tk.Label(top, font=("Sans", big + 10, "bold"), fg="white", bg="#0b0d12")
    clock.pack(side="left")
    tk.Label(top, text="HOEGH\nHUB MENU", font=("Sans", big // 2, "bold"), fg="#64d2ff", bg="#0b0d12",
             justify="right").pack(side="right")

    temp = tk.Label(top, font=("Sans", big // 2, "bold"), fg="#30d158", bg="#0b0d12")
    temp.pack(side="left", padx=(24, 0))

    def read_temp():
        # Pi CPU temperature (no fan for now, Kyle 2026-12-20): green under 70 C, orange 70-79, red 80+
        try:
            c = int(open("/sys/class/thermal/thermal_zone0/temp").read()) / 1000
        except (OSError, ValueError):
            return
        temp.config(text=f"{c:.0f}°C", fg="#30d158" if c < 70 else "#ff9f0a" if c < 80 else "#ff453a")

    def tick():
        read_temp()
        clock.config(text=time.strftime("%-I:%M") if os.name != "nt" else time.strftime("%I:%M").lstrip("0"))
        root.after(5000, tick)
    tick()

    grid = tk.Frame(root, bg="#0b0d12")
    grid.pack(fill="both", expand=True, padx=16, pady=8)
    cols = 2 if H >= W else 3
    for i, (title, sub, color, act) in enumerate(TILES):
        r, c = divmod(i, cols)
        grid.grid_rowconfigure(r, weight=1, uniform="r")
        grid.grid_columnconfigure(c, weight=1, uniform="c")
        cmd = act if act else root.destroy
        # Big title + small description (v1 had both the same size, Kyle 2026-12-20). Frame+labels so each tile taps as one.
        tile = tk.Frame(grid, bg=color, cursor="hand2")
        tile.grid(row=r, column=c, sticky="nsew", padx=8, pady=8)
        inner = tk.Frame(tile, bg=color)
        inner.place(relx=0.5, rely=0.5, anchor="center")
        wrap = max(180, W // cols - 70)
        t1 = tk.Label(inner, text=title, font=("Sans", big + 4, "bold"), fg="black", bg=color, wraplength=wrap, justify="center")
        t2 = tk.Label(inner, text=sub, font=("Sans", max(14, big // 2)), fg="#1c1c1e", bg=color, wraplength=wrap, justify="center")
        t1.pack(); t2.pack(pady=(6, 0))

        def press(_e, w=(tile, inner, t1, t2), col=color, go=cmd):
            for x in w: x.config(bg="white")
            root.after(160, lambda: ([x.config(bg=col) for x in w], go()))
        for w in (tile, inner, t1, t2):
            w.bind("<Button-1>", press)

    bottom = tk.Frame(root, bg="#0b0d12")
    bottom.pack(fill="x", padx=24, pady=(4, 20))
    for text, what in (("Turn off", "off"), ("Restart", "reboot")):
        tk.Button(bottom, text=text, command=lambda w=what: power(w), font=("Sans", big // 2 + 4, "bold"),
                  fg="white", bg="#2c2c2e", activebackground="#ff453a", relief="flat", bd=0, padx=24, pady=14
                  ).pack(side="left", padx=(0, 12))
    tk.Label(bottom, text="v" + VERSION, font=("Sans", 11), fg="#636366", bg="#0b0d12").pack(side="right")

    if os.environ.get("HUBMENU_TEST"):
        root.after(int(os.environ["HUBMENU_TEST"]), root.destroy)
    root.mainloop()


if __name__ == "__main__":
    main()
