# Pi Light Lab - Part 2: control the eave lights from the Pi
# Nash + Dad. Run in Thonny. Change the numbers and see what happens!

import time
import requests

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

LIGHTS = find_lights()            # finds the Gledopto by itself
PODS = 100                        # how many pods to play with (raise it later)

def send(state):
    """Send a message to the lights."""
    requests.post(LIGHTS + "/json/state", json=state, timeout=3)

def all_color(r, g, b):
    """Make every pod one color."""
    # "frz": False un-freezes the lights. Setting single pods (options 1 and 2) freezes them,
    # which is why color and rainbow didn't work after the chase. Nash + Dad found that bug!
    send({"on": True, "bri": 200, "seg": [{"frz": False, "fx": 0, "col": [[r, g, b]]}]})

def set_pods(colors):
    """colors = a list like ["FF0000", "00FF00", ...], one per pod."""
    data = []
    for i, c in enumerate(colors):
        data += [i, c]
    send({"on": True, "seg": {"fx": 0, "i": data}})

COLORS = {
    "red": (255, 0, 0), "green": (0, 255, 0), "blue": (0, 0, 255),
    "purple": (110, 0, 200), "gold": (255, 170, 0), "white": (255, 255, 255),
    "orange": (255, 80, 0), "pink": (255, 40, 120), "off": (0, 0, 0),
}

def team_colors():
    """Vikings purple and gold, chasing down the roof."""
    PURPLE, GOLD = "6E00C8", "FFAA00"
    for step in range(40):
        pods = []
        for i in range(PODS):
            pods.append(PURPLE if (i + step) % 6 < 3 else GOLD)
        set_pods(pods)
        time.sleep(0.15)          # smaller = faster

def countdown(seconds=10):
    """Fill the roof like a shot clock, then flash."""
    for s in range(seconds + 1):
        lit = int(PODS * s / seconds)
        set_pods(["00FF00"] * lit + ["000000"] * (PODS - lit))
        print(seconds - s)
        time.sleep(1)
    for _ in range(5):
        all_color(255, 0, 0); time.sleep(0.3)
        all_color(0, 0, 0);   time.sleep(0.3)

def pick_color():
    name = input("Color name (red, green, blue, purple, gold, white, orange, pink, off): ").strip().lower()
    if name in COLORS:
        all_color(*COLORS[name])
    else:
        print("I don't know that one. Add it to COLORS in the code!")

def rainbow():
    send({"on": True, "bri": 200, "seg": [{"frz": False, "fx": 9, "sx": 128}]})   # 9 = WLED's Rainbow effect

while True:
    print("\n1 Team colors   2 Countdown   3 Pick a color   4 Rainbow   q Quit")
    choice = input("> ").strip().lower()
    if choice == "1": team_colors()
    elif choice == "2": countdown()
    elif choice == "3": pick_color()
    elif choice == "4": rainbow()
    elif choice == "q": break
