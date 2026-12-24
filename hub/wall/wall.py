# THE LIGHT WALL: 10 across x 9 down = 90 lights
# Built by Nash, Grandpa Hoegh, Dad, Nellie and guests. Run it:  python3 ~/lights/wall.py
# Pictures and players come from the quest page, and scores go back to it:
#   https://home-hub-web-hoegh-home.vercel.app/hub/wall/

import json
import random
import threading
import time
import urllib.request
from datetime import datetime, timezone

WIDTH = 10            # lights across
HEIGHT = 9            # rows down
MIRROR = True         # True = light 1 is at the top RIGHT, seen from the front
FLIP = False          # True = light 1 is at the bottom
BRIGHT = 160          # 0 to 255

GAME_SECONDS = 60     # how long a game lasts
TARGET_SIZE = 3       # 3 = a 3 x 3 square of lights. Smaller is harder!

COLORS = {
    ".": "000000",   # off
    "Y": "FFD000",   # yellow
    "R": "FF0000",   # red
    "G": "00FF00",   # green
    "B": "0040FF",   # blue
    "P": "6E00C8",   # Vikings purple
    "O": "FFAA00",   # Vikings gold
    "W": "FFFFFF",   # white
    "K": "FF4FA3",   # pink
    "V": "3000FF",   # black light (deep violet, the closest these pods get to UV)
    "C": "00E5FF",   # cyan / ice
    "M": "FF00C8",   # magenta / neon pink
    "T": "00C896",   # teal
    "N": "FF5000",   # orange
    "L": "80FF00",   # lime / slime green
    "A": "FFB070",   # warm white (candle)
}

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

# ---------- TALKING TO THE LIGHTS ----------
wire = threading.Lock()       # one message at a time

def send(state):
    try:
        req = urllib.request.Request(LIGHTS + "/json/state", data=json.dumps(state).encode(),
                                     headers={"Content-Type": "application/json"})
        with wire:
            urllib.request.urlopen(req, timeout=3).read()
        return True
    except Exception:
        print("Can't reach the lights. Are they plugged in?")
        return False

def pod_number(x, y):
    """Which light on the cable is at column x, row y? (0,0) = top left, seen from the front."""
    if MIRROR:
        x = WIDTH - 1 - x
    if FLIP:
        y = HEIGHT - 1 - y
    if y % 2 == 1:                      # the cable snakes, so every other row runs backwards
        x = WIDTH - 1 - x
    return y * WIDTH + x

def show(picture):
    """picture = 9 rows of 10 letters. Each letter is a color from COLORS."""
    data = []
    for y in range(HEIGHT):
        for x in range(WIDTH):
            data += [pod_number(x, y), COLORS.get(picture[y][x], "000000")]
    return send({"on": True, "bri": BRIGHT, "seg": {"fx": 0, "i": data}})

def blank():
    return [["."] * WIDTH for _ in range(HEIGHT)]

def clear():
    send({"on": True, "seg": [{"frz": False, "fx": 0, "col": [[0, 0, 0]]}]})

# ---------- THE QUEST PAGE (needs internet) ----------
SITE = "https://xfnxjkstiwnrshprnzsz.supabase.co/rest/v1/quiz_answers"
KEY = "sb_publishable_cFFIRMpngL0aFzQ7SHe2eg_lpK7k9Jg"
HEADERS = {"apikey": KEY, "Authorization": "Bearer " + KEY, "Content-Type": "application/json"}

def quest_rows(kind):
    """Everything of one kind from the quest page, like all the drawings."""
    url = SITE + "?deck=eq.wallquest&card=eq." + kind + "&select=id,note"
    try:
        rows = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=8))
        return {r["id"].split("|")[-1]: json.loads(r["note"]) for r in rows}
    except Exception:
        print("(No internet right now.)")
        return {}

def players():
    crew = {"nash": "Nash", "grandpa": "Grandpa", "dad": "Dad", "nellie": "Nellie"}
    for pid, p in quest_rows("p").items():
        if p.get("gone"):
            crew.pop(pid, None)
        else:
            crew[pid] = p.get("name", pid)
    return list(crew.items())

def save_score(pid, name, score):
    now = datetime.now(timezone.utc)
    row = {"id": "wq|score|" + str(int(now.timestamp() * 1000)), "deck": "wallquest", "card": "score", "person": name, "skipped": False,
           "note": json.dumps({"who": pid, "name": name, "score": score, "by": pid, "at": now.isoformat()})}
    try:
        req = urllib.request.Request(SITE + "?on_conflict=id", data=json.dumps(row).encode(), method="POST",
                                     headers=dict(HEADERS, Prefer="resolution=merge-duplicates,return=minimal"))
        urllib.request.urlopen(req, timeout=8).read()
        print("Score saved to the scoreboard!")
    except Exception:
        print("Couldn't save the score online. Write it down and add it on the quest page.")

# ---------- 1: TEST ----------
def test_order():
    """A green dot walks across every row, starting at the top left."""
    for y in range(HEIGHT):
        for x in range(WIDTH):
            pic = blank()
            pic[y][x] = "G"
            if not show(pic):
                return
            time.sleep(0.12)

# ---------- 2: EVERYONE'S DRAWINGS ----------
def gallery():
    shown = 0
    for p in quest_rows("pic").values():
        rows = p.get("rows", [])
        if len(rows) == HEIGHT and all(len(r) == WIDTH for r in rows):
            print("  by " + p.get("name", "?"))
            show(rows)
            shown += 1
            time.sleep(5)
    if not shown:
        print("No drawings yet. Make one on the quest page!")

# ---------- 3: THE GAME ----------
DIGITS = {"0": "111101101101111", "1": "010110010010111", "2": "111001111100111", "3": "111001111001111",
          "4": "101101111001001", "5": "111100111001111", "6": "111100111101111", "7": "111001001001001",
          "8": "111101111101111", "9": "111101111001111"}

def show_number(n, color="O"):
    """Draws 0 to 99 in the middle of the wall."""
    pic = blank()
    for i, digit in enumerate(str(min(n, 99)).rjust(2)):
        if digit != " ":
            for spot, on in enumerate(DIGITS[digit]):
                if on == "1":
                    pic[2 + spot // 3][1 + i * 5 + spot % 3] = color
    show(pic)

def new_target(old):
    """Pick a new spot. The bottom row is left free for the clock."""
    while True:
        spot = (random.randint(0, WIDTH - TARGET_SIZE), random.randint(0, HEIGHT - 1 - TARGET_SIZE))
        if spot != old:
            return spot

def draw_game(target, seconds_left):
    pic = blank()
    tx, ty = target
    for y in range(ty, ty + TARGET_SIZE):
        for x in range(tx, tx + TARGET_SIZE):
            pic[y][x] = "G"
    bar = round(WIDTH * seconds_left / GAME_SECONDS)       # the clock: a bar that shrinks
    for x in range(bar):
        pic[HEIGHT - 1][x] = "B" if seconds_left > 10 else "R"
    show(pic)

def target_game():
    crew = players()
    for n, (pid, name) in enumerate(crew, 1):
        print(f"  {n} {name}")
    pick = input("Who's playing? (number) ").strip()
    if not pick.isdigit() or not 1 <= int(pick) <= len(crew):
        print("Pick a number from the list.")
        return
    pid, name = crew[int(pick) - 1]

    print("Hit the GREEN square. Scorekeeper: press Enter for every hit.")
    for n in (3, 2, 1):
        show_number(n, "Y")
        time.sleep(1)

    game = {"target": new_target(None), "on": True}
    end = time.monotonic() + GAME_SECONDS

    def clock():                                # runs beside the game and keeps the wall fresh
        while game["on"] and time.monotonic() < end:
            draw_game(game["target"], max(0, end - time.monotonic()))
            time.sleep(0.25)
        if game["on"]:
            show(["R" * WIDTH] * HEIGHT)
            print("TIME! Press Enter to see the score.")

    ticker = threading.Thread(target=clock, daemon=True)
    ticker.start()
    score = 0
    while True:
        try:
            input()
        except EOFError:
            break
        if time.monotonic() >= end:
            break
        score += 1
        game["target"] = new_target(game["target"])
        print("  hit!", score)
    game["on"] = False
    ticker.join(5)
    show_number(score)
    print(f"{name} scored {score}!")
    save_score(pid, name, score)

# ---------- MENU ----------
if __name__ == "__main__":
    clear()
    while True:
        print("\n1 Test the lights   2 Crew gallery   3 Target game   4 Clear   q Quit")
        try:
            choice = input("> ").strip().lower()
        except EOFError:
            break
        if choice == "1": test_order()
        elif choice == "2": gallery()
        elif choice == "3": target_game()
        elif choice == "4": clear()
        elif choice == "q": break
