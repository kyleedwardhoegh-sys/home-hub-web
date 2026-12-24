# Pi Light Lab - Part 3: stomp on the pressure pad, the roof lights up
# Wiring: mat wire 1 -> GPIO17 (pin 11), mat wire 2 -> GND (pin 9)

import random
import time
import requests
from gpiozero import Button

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
PODS = 100
pad = Button(17, bounce_time=0.05)   # the mat acts like a giant button

def send(state):
    requests.post(LIGHTS + "/json/state", json=state, timeout=3)

def fill(lit, color="00FF00"):
    data = []
    for i in range(PODS):
        data += [i, color if i < lit else "000000"]
    send({"on": True, "bri": 200, "seg": {"fx": 0, "i": data}})

def stomp_counter(seconds=30):
    """Every stomp lights more pods. How far up the roof can you get?"""
    count = 0
    fill(0)
    print("GO! Stomp as many times as you can in", seconds, "seconds")
    end = time.time() + seconds
    while time.time() < end:
        if pad.wait_for_press(timeout=0.1):
            count += 1
            fill(min(PODS, count * 3))
            pad.wait_for_release()
    print("Stomps:", count)
    send({"on": True, "seg": [{"frz": False, "fx": 9}]})       # rainbow celebration

def reaction_stomp():
    """Wait for GREEN, then stomp as fast as you can."""
    send({"on": True, "bri": 200, "seg": [{"frz": False, "fx": 0, "col": [[255, 0, 0]]}]})
    print("Get ready... stomp when the roof turns GREEN")
    time.sleep(random.uniform(2, 6))
    if pad.is_pressed:
        print("Too early! Try again.")
        return
    send({"seg": [{"frz": False, "col": [[0, 255, 0]]}]})
    start = time.time()
    pad.wait_for_press()
    ms = int((time.time() - start) * 1000)
    print("Reaction time:", ms, "ms")

while True:
    print("\n1 Stomp counter   2 Reaction stomp   q Quit")
    c = input("> ").strip().lower()
    if c == "1": stomp_counter()
    elif c == "2": reaction_stomp()
    elif c == "q": break
