# GRANDPA'S BINARY CLOCK, on our lights
# Grandpa Hoegh built the first one by hand in an oak box: green hours, yellow minutes, red seconds.
# Run it on the Pi:  python3 ~/lights/clock.py

import json
import time
import urllib.request

ONE_PANEL = True      # True = one 5 x 5 panel (25 lights: hours and minutes). False = the whole 10 x 9 wall, with seconds.
MIRROR = True         # True = light 1 is at the top RIGHT, seen from the front
BRIGHT = 120          # 0 to 255

GREEN, YELLOW, RED, DIM, OFF = "00FF60", "FFC000", "FF0000", "080808", "000000"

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

LIGHTS = find_lights()
WIDTH, HEIGHT = (5, 5) if ONE_PANEL else (10, 9)

# How to read a column: add up the lights that are on. The rows are worth 8, 4, 2 and 1.
# (digit, color, how many lights that column needs, column on the wall)
def columns(hour, minute, second):
    hour = hour % 12 or 12
    cols = [(hour // 10, GREEN, 1), (hour % 10, GREEN, 4), (minute // 10, YELLOW, 3), (minute % 10, YELLOW, 4)]
    if ONE_PANEL:
        return list(zip(cols, [0, 1, 3, 4]))
    return list(zip(cols + [(second // 10, RED, 3), (second % 10, RED, 4)], [0, 1, 4, 5, 8, 9]))

def picture(hour, minute, second):
    """Every light's color, as rows of columns."""
    pic = [[OFF] * WIDTH for _ in range(HEIGHT)]
    for (digit, color, lights), x in columns(hour, minute, second):
        for row, worth in enumerate([8, 4, 2, 1]):
            y = row if ONE_PANEL else row * 2 + 1
            if worth < 2 ** lights:                         # skip spots that are never needed, like Grandpa did
                pic[y][x] = color if digit & worth else DIM
    if ONE_PANEL:
        pic[4][2] = RED if second % 2 else OFF              # a red heartbeat, once a second
    return pic

def pod_number(x, y):
    """Which light on the cable is at column x, row y? The cable snakes back and forth."""
    if MIRROR:
        x = WIDTH - 1 - x
    if y % 2 == 1:
        x = WIDTH - 1 - x
    return y * WIDTH + x

def show(pic):
    data = []
    for y in range(HEIGHT):
        for x in range(WIDTH):
            data += [pod_number(x, y), pic[y][x]]
    try:
        body = json.dumps({"on": True, "bri": BRIGHT, "seg": {"fx": 0, "i": data}}).encode()
        urllib.request.urlopen(urllib.request.Request(LIGHTS + "/json/state", data=body, headers={"Content-Type": "application/json"}), timeout=3).read()
    except Exception:
        print("Can't reach the lights. Trying again...")

if __name__ == "__main__":
    print("Binary clock running. Press Ctrl+C to stop.")
    while True:
        now = time.localtime()
        show(picture(now.tm_hour, now.tm_min, now.tm_sec))
        time.sleep(1 - time.time() % 1)                     # wake up right on the next second
