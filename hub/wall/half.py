# THE FIRST HALF: 15 across x 6 down = 90 lights, on one 48 x 24 board lying on its side.
# A light show with acts. Kyle's phone picks the act; with no phone it plays the names. Ctrl+C stops it.
import json
import time
import urllib.request

WIDTH, HEIGHT = 15, 6
MIRROR = True         # True = light 1 is at the top RIGHT from the front (top LEFT from the back)
BRIGHT = 90           # 0 to 255
SECONDS = 20          # how long each clock stays up
MESSAGE = "DO NOT FEAR, {NAME}, FOR UNTO YOU A SAVIOR IS BORN"      # Nash: change this one!
NAMES = ["BRENT", "NANCY",
         "OWEN", "LEAH", "CLARA", "ELSIE", "ADA", "GRETA", "SILAS",
         "LISA", "MITCH", "NORA", "MILES", "ELOISE",
         "KYLE", "LOGAN", "NELLIE", "NASH"]      # {NAME} in the message becomes each of these in turn
ENDING = "MERRY CHRISTMAS!"             # after the last name
NAMES_PER_CLOCK = 6                     # how many names between the clocks
GOLD_WORDS = ["SAVIOR"]                 # these words are gold; the others take turns red and green

GREEN, YELLOW, RED, BLUE, WHITE, DIM, OFF = "00FF00", "FFC000", "FF0000", "0060FF", "FFFFFF", "0A0A0A", "000000"

# ---------- FIND THE LIGHTS: keeps looking until they show up ----------
import os
import socket
from concurrent.futures import ThreadPoolExecutor

MEMO = os.path.expanduser("~/.lights_address")      # remembers where the lights were last time
LIGHTS = ""

def is_wled(ip, wait=3):
    """WLED controllers answer with their version and their lights. Some makers change the brand name, so don't rely on it."""
    try:
        info = json.load(urllib.request.urlopen("http://" + ip + "/json/info", timeout=wait))
        return ip if "leds" in info and "ver" in info else None
    except Exception:
        return None

def why_not(ip):
    """Say exactly what happens when we knock on one address."""
    try:
        info = json.load(urllib.request.urlopen("http://" + ip + "/json/info", timeout=8))
        print(f"  {ip} answered: brand {info.get('brand')}, version {info.get('ver')}, lights {info.get('leds', {}).get('count')}")
        return ip if "leds" in info else None
    except Exception as e:
        print(f"  {ip} did not answer: {type(e).__name__} {e}")
        return None

def my_address():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))                  # sends nothing; just asks "what's my address?"
        return s.getsockname()[0]
    except OSError:
        return ""

HOME_ADDRESS = "192.168.40.79"                       # where the lights live at home

def try_home_address(me):
    """The lights may have joined this WiFi but kept their address from home. Give the Pi a second,
    temporary address in that range (it goes away when the Pi restarts) and knock on the old door."""
    import subprocess
    if me.startswith("192.168.40."):
        return None
    try:
        route = subprocess.run(["ip", "route", "get", "8.8.8.8"], capture_output=True, text=True, timeout=5).stdout.split()
        card = route[route.index("dev") + 1]
        subprocess.run(["sudo", "-n", "ip", "addr", "add", "192.168.40.250/24", "dev", card], capture_output=True, timeout=5)
    except Exception as e:
        print("  (couldn't check the home address: " + str(e) + ")")
        return None
    print("  Also trying their old address from home, " + HOME_ADDRESS + "...")
    return is_wled(HOME_ADDRESS)

def find_lights():
    global LIGHTS
    tries = 0
    while True:
        tries += 1
        me = my_address()
        try:
            last = open(MEMO).read().strip()
        except OSError:
            last = ""
        found = last and is_wled(last)
        if not found and me:
            net = me.rsplit(".", 1)[0] + "."
            print(f"Search {tries}: this Pi is {me}. Checking {net}1 to {net}254...")
            with ThreadPoolExecutor(50) as pool:
                hits = [h for h in pool.map(is_wled, [net + str(n) for n in range(1, 255)]) if h]
            found = hits[0] if hits else why_not(net + "44") or try_home_address(me)   # .44 = where Kyle's phone sees them at his parents' house
            if found == HOME_ADDRESS:
                print("They joined this WiFi but kept their HOME address. That works for now.")
        if found:
            print("FOUND THE LIGHTS at " + found)
            with open(MEMO, "w") as f:
                f.write(found)
            LIGHTS = "http://" + found
            return
        print("Not here yet. Are the lights plugged in and on the SAME WiFi as this Pi? Looking again in 5 seconds.")
        time.sleep(5)

# Every letter is 5 rows tall. # = on
FONT = {
    "0": "### #.# #.# #.# ###", "1": ".#. ##. .#. .#. ###", "2": "### ..# ### #.. ###", "3": "### ..# ### ..# ###", "4": "#.# #.# ### ..# ..#",
    "5": "### #.. ### ..# ###", "6": "### #.. ### #.# ###", "7": "### ..# ..# ..# ..#", "8": "### #.# ### #.# ###", "9": "### #.# ### ..# ###",
    "A": ".#. #.# ### #.# #.#", "B": "##. #.# ##. #.# ##.", "C": ".## #.. #.. #.. .##", "D": "##. #.# #.# #.# ##.", "E": "### #.. ##. #.. ###",
    "F": "### #.. ##. #.. #..", "G": ".## #.. #.# #.# .##", "H": "#.# #.# ### #.# #.#", "I": "### .#. .#. .#. ###", "J": "..# ..# ..# #.# .#.",
    "K": "#.# #.# ##. #.# #.#", "L": "#.. #.. #.. #.. ###", "M": "#...# ##.## #.#.# #...# #...#", "N": "#..# ##.# #.## #..# #..#", "O": "### #.# #.# #.# ###",
    "P": "### #.# ### #.. #..", "Q": "### #.# #.# ### ..#", "R": "##. #.# ##. #.# #.#", "S": ".## #.. .#. ..# ##.", "T": "### .#. .#. .#. .#.",
    "U": "#.# #.# #.# #.# ###", "V": "#.# #.# #.# #.# .#.", "W": "#...# #...# #.#.# ##.## #...#", "X": "#.# #.# .#. #.# #.#", "Y": "#.# #.# .#. .#. .#.",
    "Z": "### ..# .#. #.. ###", "!": "# # # . #", ".": ". . . . #", ",": ".. .. .. .# #.", " ": ".. .. .. .. ..",
}

def blank():
    return [[OFF] * WIDTH for _ in range(HEIGHT)]

def draw(pic, letter, left, color, top=0):
    for y, row in enumerate(FONT.get(letter, FONT[" "]).split()):
        for x, dot in enumerate(row):
            if dot == "#" and 0 <= left + x < WIDTH:
                pic[top + y][left + x] = color

def clock_picture(now):
    """The time, like 12:34. It is exactly 15 lights wide."""
    pic, hour = blank(), now.tm_hour % 12 or 12
    if hour >= 10:
        draw(pic, "1", 0, GREEN)
    draw(pic, str(hour % 10), 4, GREEN)
    if now.tm_sec % 2 == 0:
        pic[1][7] = pic[3][7] = WHITE
    draw(pic, str(now.tm_min // 10), 8, YELLOW)
    draw(pic, str(now.tm_min % 10), 12, YELLOW)
    for x in range(round(WIDTH * now.tm_sec / 59)):       # the bottom row fills up once a minute
        pic[5][x] = RED
    return pic

def binary_picture(now):
    """Grandpa's clock: add up the lights in each column. The rows are worth 8, 4, 2 and 1."""
    pic, hour = blank(), now.tm_hour % 12 or 12
    columns = [(hour // 10, 1, GREEN, 1), (hour % 10, 4, GREEN, 3), (now.tm_min // 10, 3, YELLOW, 6), (now.tm_min % 10, 4, YELLOW, 8),
               (now.tm_sec // 10, 3, RED, 11), (now.tm_sec % 10, 4, RED, 13)]
    for digit, lights, color, x in columns:
        for row, worth in enumerate((8, 4, 2, 1)):
            if worth < 2 ** lights:
                pic[row + 1][x] = color if digit & worth else DIM
    return pic

def light_number(x, y):
    """Which light on the cable is at column x, row y, seen from the front? The cable snakes back and forth."""
    if MIRROR:
        x = WIDTH - 1 - x
    if y % 2 == 1:
        x = WIDTH - 1 - x
    return y * WIDTH + x

misses = 0

def show(pic):
    global misses
    data = []
    for y in range(HEIGHT):
        for x in range(WIDTH):
            data += [light_number(x, y), pic[y][x]]
    for spare in range(WIDTH * HEIGHT, 94):                # the 4 lights we don't use stay dark
        data += [spare, OFF]
    try:
        body = json.dumps({"on": True, "bri": BRIGHT, "transition": 0, "seg": {"fx": 0, "i": data}}).encode()
        urllib.request.urlopen(urllib.request.Request(LIGHTS + "/json/state", data=body, headers={"Content-Type": "application/json"}), timeout=3).read()
    except Exception:
        misses += 1
        if misses >= 3:                                    # one hiccup is fine; three in a row means go find them
            print("Lost the lights. Looking for them...")
            find_lights()
            misses = 0
        return
    misses = 0

def test_rows():
    """Fill one row at a time, left to right. A jumbled row means a light is in the wrong hole."""
    pic = blank()
    for y, color in enumerate((RED, YELLOW, GREEN, BLUE, WHITE, RED)):
        for x in range(WIDTH):
            pic[y][x] = color
            show(pic)
    time.sleep(2)

STAR = "...#... ...#... ####### .#####. ..###.. .##.##.".split()

def word_colors(text):
    """One color for each letter, so a whole word matches."""
    colors, turn = [], 0
    for word in text.split(" "):
        if word.strip(",.!") in GOLD_WORDS:
            color = YELLOW
        else:
            color, turn = (RED, GREEN)[turn % 2], turn + 1
        colors += [color] * (len(word) + 1)               # +1 for the space after it
    return colors

def star_picture():
    pic = blank()
    for y, row in enumerate(STAR):
        for x, dot in enumerate(row):
            if dot == "#":
                pic[y][x + (WIDTH - 7) // 2] = YELLOW
    return pic

def scroll_frames(text):
    colors = word_colors(text)
    length = sum(len(FONT.get(c, FONT[" "]).split()[0]) + 1 for c in text)
    for step in range(WIDTH + length):
        pic, x = blank(), WIDTH - step
        for n, c in enumerate(text):
            draw(pic, c, x, colors[n])
            x += len(FONT.get(c, FONT[" "]).split()[0]) + 1
        yield pic, 0.09

# ---------- THE SHOW: Kyle's phone picks the act ----------
# Remote:  https://home-hub-web-hoegh-home.vercel.app/hub/wall/party/
# Drawing: https://home-hub-web-hoegh-home.vercel.app/hub/wall/draw/
# Each act hands out (picture, seconds) pairs forever. Tapping Next on the phone stops it and starts another.
import colorsys
import math
import random
import threading

DATABASE = "https://xfnxjkstiwnrshprnzsz.supabase.co/rest/v1/quiz_answers?deck=eq.lightshow&select=id,note&order=id.desc&limit=12"
KEY = "sb_publishable_cFFIRMpngL0aFzQ7SHe2eg_lpK7k9Jg"
TOO_OLD = 6 * 3600                      # after 6 quiet hours, forget the phone and just play the names
WANT = {"act": "names", "key": 0}       # what to play; the key goes up every time someone asks for something
LAST_PRESS = 0                          # the newest button press we have already obeyed
DRAWINGS = []                           # family drawings, newest first
playing = 0

PAINT = {".": OFF, "R": RED, "G": GREEN, "Y": YELLOW, "B": BLUE, "W": WHITE, "O": "FF5000", "P": "FF20A0", "V": "8000FF"}

class NextAct(Exception):
    """The phone asked for something new."""

def choose(act):
    WANT.update(act=act, key=WANT["key"] + 1)

def wait(seconds):
    end = time.time() + seconds
    while True:
        if WANT["key"] != playing:
            raise NextAct
        left = end - time.time()
        if left <= 0:
            return
        time.sleep(min(left, 0.1))

def read_phone():
    """Look once for what the phone wants and for new drawings."""
    global DRAWINGS, LAST_PRESS
    ask = urllib.request.Request(DATABASE, headers={"apikey": KEY, "Authorization": "Bearer " + KEY})
    fresh, now = [], time.time()
    for row in json.load(urllib.request.urlopen(ask, timeout=5)):
        try:
            note = json.loads(row["note"])
            if now - note["t"] / 1000 > TOO_OLD:
                continue
            if row["id"] == "ls|remote":
                if note["t"] != LAST_PRESS:
                    LAST_PRESS = note["t"]
                    choose(note["act"])
            elif len(note["pic"]) == WIDTH * HEIGHT and set(note["pic"]) <= set(PAINT):
                fresh.append((row["id"], note["pic"]))
        except (KeyError, TypeError, ValueError):
            continue
    DRAWINGS = fresh

def listen():
    while True:
        try:
            read_phone()
        except Exception:
            pass                        # no internet for a moment? Keep playing.
        time.sleep(0.7)

def rainbow(n):
    r, g, b = colorsys.hsv_to_rgb(n % 24 / 24, 1, 1)
    return "%02X%02X%02X" % (round(r * 255), round(g * 255), round(b * 255))

def art(rows, left=None):
    """Turn letters (R G Y B W O P V) into a picture, centered."""
    rows, pic = rows.split(), blank()
    left = (WIDTH - len(rows[0])) // 2 if left is None else left
    for y, row in enumerate(rows):
        for x, dot in enumerate(row):
            pic[y][left + x] = PAINT[dot]
    return pic

def act_dark():
    while True:
        yield blank(), 1

def act_light():
    """One light walks the whole cable, picks up friends, and fills the wall."""
    path = [None] * (WIDTH * HEIGHT)
    for y in range(HEIGHT):
        for x in range(WIDTH):
            path[light_number(x, y)] = (x, y)
    while True:
        pic = blank()
        yield pic, 0.8
        spot, tail, step = 0, 1, 1
        while spot < len(path) + tail:
            pic = blank()
            for n in range(tail):
                if 0 <= spot - n < len(path):
                    x, y = path[spot - n]
                    pic[y][x] = WHITE if tail == 1 else rainbow(n * 2)
            yield pic, 0.06
            if spot >= 2 * WIDTH:
                tail, step = min(tail + 1, 12), 2
            spot += step
        pic = blank()
        for x in range(WIDTH):
            for y in range(HEIGHT):
                pic[y][x] = rainbow(x * 24 // WIDTH)
            yield pic, 0.06
        yield pic, 3

def act_color():
    """Rainbow waves, then rings from the middle."""
    while True:
        for t in range(48):
            yield [[rainbow(x + y * 2 - t) for x in range(WIDTH)] for y in range(HEIGHT)], 0.08
        for t in range(48):
            yield [[rainbow(int(math.hypot(x - 7, (y - 2.5) * 1.6) * 2) - t) for x in range(WIDTH)] for y in range(HEIGHT)], 0.08

TREE = "....Y.... ...GGG... ..GGGGG.. .GGGGGGG. GGGGGGGGG ....O...."
PICTURES = [
    ".RR.RR. RRRRRRR RRRRRRR .RRRRR. ..RRR.. ...R...",
    ".YYYYYY. YY.YY.YY YYYYYYYY Y.YYYY.Y YY....YY .YYYYYY.",
    "...OOOOO... .OOOOOOOOO. OOOWOWOWOOO .OOOOOOOOO. ...OOOOO...",
    ".Y...Y. ..YYY.. RRRYRRR YYYYYYY RRRYRRR RRRYRRR",
]

def act_pictures():
    """A tree with snow, a heart, a smiley, a football and a present."""
    while True:
        snow = [(random.randrange(WIDTH), random.randrange(HEIGHT)) for _ in range(9)]
        for t in range(28):
            pic, tree = blank(), art(TREE)
            for x, y in snow:
                pic[(y + t // 2) % HEIGHT][x] = WHITE
            for y in range(HEIGHT):
                for x in range(WIDTH):
                    if tree[y][x] != OFF:
                        pic[y][x] = tree[y][x]
            for n, (x, y) in enumerate([(6, 2), (8, 2), (5, 3), (7, 3), (9, 3), (4, 4), (6, 4), (8, 4), (10, 4)]):
                if (n + t // 2) % 3 == 0:
                    pic[y][x] = (RED, BLUE, YELLOW)[n % 3]
            yield pic, 0.2
        for rows in PICTURES:
            yield art(rows), 3.5

def act_grandpa():
    """The time, then the same time on Grandpa's binary clock."""
    while True:
        for picture, seconds in ((clock_picture, 8), (binary_picture, 15)):
            for _ in range(seconds):
                yield picture(time.localtime()), 1 - time.time() % 1

def act_draw():
    """Family drawings. A new one jumps to the front."""
    newest, spot = None, 0
    while True:
        if not DRAWINGS:
            for frame in scroll_frames("DRAW A PICTURE!"):
                yield frame
                if DRAWINGS:
                    break
            continue
        drawings = list(DRAWINGS)
        if drawings[0][0] != newest:
            newest, spot = drawings[0][0], 0
        dots = drawings[spot % len(drawings)][1]
        pic = [[PAINT[dots[y * WIDTH + x]] for x in range(WIDTH)] for y in range(HEIGHT)]
        for _ in range(12):                                 # 6 seconds, unless a new one shows up
            yield pic, 0.5
            if DRAWINGS and DRAWINGS[0][0] != newest:
                break
        else:
            spot += 1

def act_fireworks():
    """10, 9, 8... then fireworks until the phone says Next."""
    for n in range(10, 0, -1):
        pic, color = blank(), GREEN if n > 6 else YELLOW if n > 3 else RED
        for i, digit in enumerate(str(n)):
            draw(pic, digit, 6 if n < 10 else 4 + i * 4, color)
        for x in range(round(WIDTH * n / 10)):
            pic[5][x] = color
        yield pic, 0.9
    while True:
        cx, cy, hue = random.randrange(3, WIDTH - 3), random.choice((1, 2)), random.randrange(24)
        for y in range(HEIGHT - 1, cy, -1):
            pic = blank()
            pic[y][cx] = WHITE
            yield pic, 0.05
        for size in range(1, 6):
            pic = blank()
            for y in range(HEIGHT):
                for x in range(WIDTH):
                    if abs(math.hypot(x - cx, y - cy) - size) < 0.6:
                        pic[y][x] = rainbow(hue + size)
            yield pic, 0.08
        yield blank(), 0.15

turn = 0

def act_names():
    """The message for everyone, one name at a time. This is the one to leave running."""
    global turn
    while True:
        for _ in range(NAMES_PER_CLOCK):
            name = NAMES[turn % len(NAMES)]
            turn += 1
            print("Now showing:", name)
            yield from scroll_frames(MESSAGE.replace("{NAME}", name).upper())
            yield star_picture(), 5
            if turn % len(NAMES) == 0:                      # that was the last name
                yield from scroll_frames(ENDING.upper())
                yield star_picture(), 5
        for picture in (clock_picture, binary_picture):
            for _ in range(SECONDS):
                yield picture(time.localtime()), 1 - time.time() % 1

def act_test():
    """Fill one row at a time, left to right. A jumbled row means a light is in the wrong hole."""
    while True:
        pic = blank()
        for y, color in enumerate((RED, YELLOW, GREEN, BLUE, WHITE, RED)):
            for x in range(WIDTH):
                pic[y][x] = color
                yield pic, 0
        yield pic, 4

ACTS = {"dark": act_dark, "light": act_light, "color": act_color, "pictures": act_pictures, "grandpa": act_grandpa,
        "draw": act_draw, "fireworks": act_fireworks, "names": act_names, "test": act_test}
AUTO = [("light", 22), ("color", 18), ("pictures", 22), ("grandpa", 23), ("fireworks", 30)]     # hands-free: act, seconds

def play(act, limit=None):
    print("Act:", act)
    start = time.time()
    for pic, seconds in ACTS.get(act, act_names)():
        (show_fast if act in ("game", "hymns") else show)(pic)
        wait(seconds)
        if limit and time.time() - start > limit:
            return

def run():
    global playing, turn
    while True:
        playing, act = WANT["key"], WANT["act"]
        turn = 0
        try:
            if act == "auto":
                for name, seconds in AUTO:
                    play(name, seconds)
                act = "names"
            play(act)
        except NextAct:
            pass

# ---------- LIGHT BALL: two phones, one wall ----------
# The Pi hands the controller page straight to the phones (same WiFi), so there is no internet lag.
# Players start here: https://home-hub-web-hoegh-home.vercel.app/hub/wall/play/
import socket as net
import struct
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8090
PADDLE = 2                              # lights tall
WIN = 5                                 # points to win a battle
LIVES = 3                               # misses allowed when teaming up
FIRST_SPEED, TOP_SPEED = 6.0, 15.0      # lights per second
SIDES = {"L": BLUE, "R": "FF5000"}      # left is blue, right is orange (seen from the front)
SIDE_NAMES = {"L": "blue", "R": "orange"}
BEST_FILE = os.path.expanduser("~/.light_ball_best")

LOCK = threading.RLock()
PLAYERS = {"L": None, "R": None}
GAME = {"phase": "lobby", "mode": "", "score": {"L": 0, "R": 0}, "rally": 0, "lives": LIVES, "say": "", "start": None}

def best_rally(new=None):
    try:
        best = int(open(BEST_FILE).read())
    except (OSError, ValueError):
        best = 0
    if new is not None and new > best:
        try:
            with open(BEST_FILE, "w") as f:
                f.write(str(new))
        except OSError:
            pass
    return best

def drop_quiet_players():
    """A phone that has been silent for 15 seconds gives up its seat."""
    with LOCK:
        for side, p in PLAYERS.items():
            if p and time.time() - p["seen"] > 15:
                PLAYERS[side] = None

def phone_says(msg):
    """One message from a phone. The answer tells the phone what to show."""
    if msg.get("do") == "hymn":
        return hymn_says(msg)
    who = str(msg.get("id", ""))[:40]
    with LOCK:
        drop_quiet_players()
        side = next((s for s, p in PLAYERS.items() if p and p["id"] == who), None)
        do = msg.get("do")
        if do == "join" and not side and who:
            side = next((s for s in "LR" if not PLAYERS[s]), None)
            if side:
                name = "".join(c for c in str(msg.get("name", "")).upper() if c in FONT and c not in ",.!").strip()[:10]
                PLAYERS[side] = {"id": who, "name": name or SIDE_NAMES[side].upper(), "y": 0.5, "smash": 0, "seen": time.time()}
                if WANT["act"] != "game":
                    choose("game")
        if side:
            me = PLAYERS[side]
            me["seen"] = time.time()
            if isinstance(msg.get("y"), (int, float)):
                me["y"] = min(1.0, max(0.0, float(msg["y"])))
            if msg.get("smash"):
                me["smash"] = time.time()
            if do == "leave":
                PLAYERS[side] = None
                side = None
            elif do in ("battle", "team", "practice") and GAME["phase"] == "lobby":
                if do == "practice" or all(PLAYERS.values()):
                    GAME["start"] = do
        return {"side": side, "color": SIDE_NAMES.get(side), "phase": GAME["phase"], "mode": GAME["mode"], "score": GAME["score"], "rally": GAME["rally"],
                "lives": GAME["lives"], "say": GAME["say"], "best": best_rally(), "names": {s: p["name"] if p else None for s, p in PLAYERS.items()}}

class Ball:
    """The ball and both paddles. Positions are in lights; x = 0 is the left edge from the front."""
    def __init__(self, toward):
        self.x, self.y = (WIDTH - 1) / 2, random.uniform(1, HEIGHT - 2)
        self.way, self.vy, self.speed, self.hot, self.hits = toward, random.choice((-1, 1)) * random.uniform(0.8, 2), FIRST_SPEED, False, 0

    def step(self, dt, tops, smashed):
        """Move. Answers 'hit' after a save, 'L' or 'R' when that side missed, or None."""
        self.x += self.way * self.speed * (1.6 if self.hot else 1) * dt
        self.y += self.vy * dt
        if self.y < 0:
            self.y, self.vy = -self.y, abs(self.vy)
        elif self.y > HEIGHT - 1:
            self.y, self.vy = 2 * (HEIGHT - 1) - self.y, -abs(self.vy)
        self.y = min(HEIGHT - 1, max(0, self.y))
        side = "L" if self.way < 0 else "R"
        depth = self.x if side == "L" else WIDTH - 1 - self.x        # how far the ball is from that player's edge
        if depth <= 1:
            off = self.y - (tops[side] + (PADDLE - 1) / 2)
            if abs(off) <= PADDLE / 2 + 0.35:
                self.way, self.hits = -self.way, self.hits + 1
                self.x = 1 if side == "L" else WIDTH - 2
                self.speed = min(TOP_SPEED, self.speed * 1.07)
                self.vy = max(-7, min(7, off * 4 + random.uniform(-0.8, 0.8)))
                self.hot = smashed[side]
                return "hit"
            if depth <= -0.5:
                return side
        return None

class Robot:
    """The practice partner. It is late and a little sloppy on purpose."""
    def __init__(self):
        self.top, self.aim = (HEIGHT - PADDLE) / 2, 0
    def step(self, dt, ball, side):
        coming = (side == "L") == (ball.way < 0)
        if random.random() < dt * 1.5:
            self.aim = random.uniform(-2.2, 2.2)
        goal = (ball.y - 0.5 + self.aim if coming else (HEIGHT - PADDLE) / 2)
        self.top += max(-3.6 * dt, min(3.6 * dt, goal - self.top))
        self.top = max(0, min(HEIGHT - PADDLE, self.top))
        return self.top

def fade(color, part):
    return "".join("%02X" % int(int(color[i:i + 2], 16) * part) for i in (0, 2, 4))

def court(tops, ball=None, trail=()):
    pic = blank()
    for y in range(0, HEIGHT, 2):
        pic[y][WIDTH // 2] = "101010"
    for n, (x, y) in enumerate(trail):
        if 0 <= x < WIDTH:
            pic[y][x] = fade(YELLOW if ball and ball.hot else WHITE, 0.05 + 0.08 * n)
    if ball:
        x, y = round(ball.x), round(ball.y)
        if 0 <= x < WIDTH:
            pic[y][x] = YELLOW if ball.hot else WHITE
    for side, x in (("L", 0), ("R", WIDTH - 1)):
        if side in tops:
            for n in range(PADDLE):
                pic[max(0, min(HEIGHT - PADDLE, round(tops[side]))) + n][x] = SIDES[side]
    return pic

def paddle_top(side):
    p = PLAYERS[side]
    return p["y"] * (HEIGHT - PADDLE) if p else (HEIGHT - PADDLE) / 2

def score_picture():
    pic = blank()
    if GAME["mode"] == "team":
        text = str(GAME["rally"])
        left = (WIDTH - 4 * len(text) + 1) // 2
        for n, c in enumerate(text):
            draw(pic, c, left + 4 * n, YELLOW)
        for n in range(GAME["lives"]):
            pic[HEIGHT - 1][WIDTH // 2 - 2 + n * 2] = RED
    else:
        draw(pic, str(GAME["score"]["L"]), 2, SIDES["L"])
        draw(pic, str(GAME["score"]["R"]), WIDTH - 5, SIDES["R"])
        pic[2][WIDTH // 2] = WHITE
    return pic

def one_ball(toward, robot):
    """Play one ball. Pictures come out; the side that missed comes back at the end."""
    ball, trail, last = Ball(toward), [], time.time()
    tops = {s: paddle_top(s) for s in "LR"}
    for n in range(6):                                      # blink so everybody sees where it starts
        tops = {s: paddle_top(s) for s in "LR"}
        yield court(tops, ball if n % 2 == 0 else None), 0.15
    last = time.time()
    while True:
        now = time.time()
        dt, last = min(now - last, 0.12), now
        with LOCK:
            tops = {s: robot[1].step(dt, ball, s) if robot and robot[0] == s else paddle_top(s) for s in "LR"}
            smashed = {s: bool(PLAYERS[s] and now - PLAYERS[s]["smash"] < 0.35) for s in "LR"}
        result = ball.step(dt, tops, smashed)
        if result == "hit":
            GAME["rally"] += 1
        spot = (round(ball.x), round(ball.y))
        if not trail or trail[-1] != spot:
            trail = (trail + [spot])[-4:]
        yield court(tops, ball, trail[:-1]), 0.04
        if result in ("L", "R"):
            return result

def seats_ok(robot):
    drop_quiet_players()
    return all(PLAYERS[s] or (robot and robot[0] == s) for s in "LR")

def match(mode):
    human = next((s for s in "LR" if PLAYERS[s]), "L")
    robot = ("R" if human == "L" else "L", Robot()) if mode == "practice" else None
    GAME.update(phase="play", mode=mode, score={"L": 0, "R": 0}, rally=0, lives=LIVES, say="")
    for n in "321":
        pic = blank()
        draw(pic, n, 6, YELLOW)
        yield pic, 0.7
    toward = random.choice((-1, 1))
    while True:
        missed = yield from one_ball(toward, robot)
        if not seats_ok(robot):
            GAME["say"] = "A phone left the game."
            return
        toward = -1 if missed == "L" else 1                 # the next ball goes to whoever just missed
        if mode == "team":
            GAME["lives"] -= 1
            yield score_picture(), 1.6
            if GAME["lives"] <= 0:
                best = best_rally()
                best_rally(GAME["rally"])
                saves = f"{GAME['rally']} SAVE" + ("" if GAME["rally"] == 1 else "S")
                GAME["say"] = saves.lower() + " together!" + (" New record!" if GAME["rally"] > best else f" Record: {best}")
                yield from scroll_frames(saves + "!" + (" NEW RECORD!" if GAME["rally"] > best else ""))
                return
        else:
            winner = "R" if missed == "L" else "L"
            GAME["score"][winner] += 1
            yield score_picture(), 1.6
            if GAME["score"][winner] >= WIN:
                name = PLAYERS[winner]["name"] if PLAYERS[winner] else "ROBOT"
                GAME["say"] = name.title() + " wins!"
                order = range(WIDTH) if winner == "L" else range(WIDTH - 1, -1, -1)
                pic = blank()
                for x in order:                             # the winner's color sweeps across
                    for y in range(HEIGHT):
                        pic[y][x] = SIDES[winner]
                    yield pic, 0.04
                yield from scroll_frames(name + " WINS!")
                return

def act_game():
    """Waits for phones, plays, and goes back to the names after 2 quiet minutes."""
    quiet = time.time()
    GAME.update(phase="lobby", start=None, say="")
    try:
        while True:
            GAME.update(phase="lobby", start=None)
            t = 0
            while not GAME["start"]:
                drop_quiet_players()
                if any(PLAYERS.values()):
                    quiet = time.time()
                elif time.time() - quiet > 120:
                    choose("names")
                pic = court({s: paddle_top(s) for s in "LR" if PLAYERS[s]})
                x = abs((t // 2) % (2 * (WIDTH - 5)) - (WIDTH - 5)) + 2         # a ball drifts back and forth while we wait
                pic[abs((t // 3) % 10 - 5)][x] = "505050"
                t += 1
                yield pic, 0.05
            mode, GAME["start"] = GAME["start"], None
            yield from match(mode)
    finally:
        GAME.update(phase="lobby", start=None)

# ---------- a faster way to send pictures: DDP, a light language WLED understands ----------
FAST = {"works": None, "tries": 0, "socket": net.socket(net.AF_INET, net.SOCK_DGRAM), "n": 0}

def ddp_packet(pic, count):
    lights = bytearray(94 * 3)
    for y in range(HEIGHT):
        for x in range(WIDTH):
            at = light_number(x, y) * 3
            lights[at:at + 3] = bytes.fromhex(pic[y][x])
    return struct.pack("!BBBBIH", 0x41, count % 15 + 1, 0x0B, 1, 0, len(lights)) + bytes(lights)

def show_fast(pic):
    """Use the fast language if the lights say they hear it. Otherwise use the regular one."""
    if FAST["works"] is False:
        return show(pic)
    try:
        FAST["n"] += 1
        FAST["socket"].sendto(ddp_packet(pic, FAST["n"]), (LIGHTS.split("//")[1].split(":")[0], DDP_PORT))
        if FAST["works"] is None and FAST["n"] % 12 == 0:
            info = json.load(urllib.request.urlopen(LIGHTS + "/json/info", timeout=2))
            FAST["tries"] += 1
            if info.get("live"):
                FAST["works"] = True
                print("Fast pictures: yes")
            elif FAST["tries"] >= 3:
                FAST["works"] = False
                print("Fast pictures: no. Using the regular way.")
    except Exception:
        FAST["tries"] += 1
        if FAST["tries"] >= 3:
            FAST["works"] = False

DDP_PORT = 4048

PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,viewport-fit=cover"><title>Light Ball</title>
<style>*{box-sizing:border-box;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none;-webkit-tap-highlight-color:transparent}html,body{height:100%;margin:0;overflow:hidden;overscroll-behavior:none}
body{background:#0b0f1a;color:#fff;font:20px/1.35 system-ui,"Segoe UI",sans-serif;--me:#2f7de0}section{height:100%;padding:max(14px,env(safe-area-inset-top)) 14px max(14px,env(safe-area-inset-bottom));display:flex;flex-direction:column;gap:12px;max-width:560px;margin:0 auto}section[hidden]{display:none}
h1{font-size:36px;margin:8px 0 0}p{margin:0;color:#cdd4e4}input{font-size:24px;padding:14px;border-radius:12px;border:2px solid #46506a;background:#141b2e;color:#fff;width:100%;-webkit-user-select:text;user-select:text}
button{font:700 22px system-ui,"Segoe UI",sans-serif;color:#fff;background:#1a2236;border:2px solid #46506a;border-radius:14px;min-height:64px;padding:8px 16px}button:disabled{opacity:.4}.go{background:#1f9d49;border-color:#1f9d49}.quiet{font-size:17px;min-height:48px;margin-top:auto}
#you{color:var(--me)}#say{color:#ffd76a;min-height:1.4em}#top{display:flex;justify-content:space-between;font-size:26px;font-weight:800}
#pad{flex:1;border-radius:18px;background:#141b2e;border:3px solid var(--me);position:relative;touch-action:none;overflow:hidden}#bar{position:absolute;left:8%;right:8%;height:33.33%;top:33.33%;border-radius:14px;background:var(--me);pointer-events:none}#pad span{position:absolute;left:0;right:0;bottom:8px;text-align:center;font-size:16px;color:#aab2c5;pointer-events:none}
#smash{min-height:110px;font-size:32px;background:#c98a00;border-color:#ffc000;touch-action:none}#smash.on{background:#ffc000;color:#221800}#lost{position:fixed;left:0;right:0;bottom:0;background:#a32020;text-align:center;padding:10px;font-size:17px}#lost[hidden]{display:none}</style></head><body>
<section id="join"><h1>Light Ball</h1><p>Your phone moves a paddle on the light wall. Keep the ball from getting past you.</p><input id="name" maxlength="10" placeholder="Your name" autocomplete="off" autocapitalize="words" aria-label="Your name"><button class="go" id="go">Join</button><p id="full"></p></section>
<section id="lobby" hidden><h1>You are <span id="you"></span></h1><p id="where"></p><p id="who"></p><p id="say"></p><button class="go" id="battle">Battle: first to 5</button><button class="go" id="team">Team up: longest rally</button><button id="practice">Practice with the robot</button><p id="best"></p><button class="quiet" id="leave">Leave</button></section>
<section id="play" hidden><div id="top"><span id="a"></span><span id="b"></span></div><div id="pad"><div id="bar"></div><span>Slide up and down</span></div><button id="smash">SMASH</button><p style="text-align:center;font-size:16px">Tap SMASH just as the ball reaches you.</p></section>
<div id="lost" hidden>Lost the wall. Is this phone on the same WiFi as the Pi?</div>
<script>
const $=i=>document.getElementById(i),id=Math.random().toString(36).slice(2)+Date.now().toString(36);let y=.5,smash=false,todo=null,name="",S=null,bad=0,joined=false;
try{$("name").value=localStorage.getItem("lb")||""}catch(e){}
function view(){const j=S&&S.side;$("join").hidden=!!j;$("lobby").hidden=!j||S.phase!=="lobby";$("play").hidden=!j||S.phase!=="play";if(!j){if(joined){joined=false;$("full").textContent="You were away for a bit. Tap Join to get back in."}return}joined=true;
document.body.style.setProperty("--me",S.side==="L"?"#2f7de0":"#f26a1b");$("you").textContent=S.color;$("where").textContent="You have the "+(S.side==="L"?"left":"right")+" side of the wall, looking at the front.";const o=S.names[S.side==="L"?"R":"L"];
$("who").textContent=o?"Playing with "+o+".":"Waiting for a second player to join.";$("battle").disabled=$("team").disabled=!o;$("say").textContent=S.say;$("best").textContent=S.best?"Best rally on this wall: "+S.best:"";
if(S.mode==="team"){$("a").textContent="Saves: "+S.rally;$("b").textContent="Misses left: "+S.lives}else{const n=s=>S.names[s]||"ROBOT";$("a").textContent=n("L")+" "+S.score.L;$("b").textContent=S.score.R+" "+n("R")}}
async function loop(){for(;;){const m={id,y,smash,do:todo,name};const t=todo;smash=false;todo=null;let ok=false;if(S&&S.side||t){try{const c=new AbortController(),k=setTimeout(()=>c.abort(),2500),r=await fetch("/say",{method:"POST",body:JSON.stringify(m),signal:c.signal});S=await r.json();clearTimeout(k);ok=true;if(t==="join")$("full").textContent=S.side?"":"Two people are already playing. Try again in a minute.";view()}catch(e){if(t&&!todo)todo=t;if(m.smash)smash=true}
bad=ok?0:bad+1;$("lost").hidden=bad<3}await new Promise(d=>setTimeout(d,!ok&&bad?400:S&&S.phase==="play"?25:150))}}
$("go").onclick=()=>{name=$("name").value.trim();try{localStorage.setItem("lb",name)}catch(e){}$("name").blur();todo="join"};for(const b of["battle","team","practice"])$(b).onclick=()=>todo=b;$("leave").onclick=()=>{joined=false;$("full").textContent="";todo="leave"};
const pad=$("pad");function slide(e){const r=pad.getBoundingClientRect();y=Math.min(1,Math.max(0,((e.clientY-r.top)/r.height-1/6)/(2/3)));$("bar").style.top=y*66.67+"%"}
pad.addEventListener("pointerdown",e=>{e.preventDefault();try{pad.setPointerCapture(e.pointerId)}catch(x){}slide(e)});pad.addEventListener("pointermove",e=>{if(e.buttons||e.pointerType==="touch")slide(e)});
$("smash").addEventListener("pointerdown",e=>{e.preventDefault();smash=true;$("smash").classList.add("on");setTimeout(()=>$("smash").classList.remove("on"),150);if(navigator.vibrate)navigator.vibrate(20)});loop();
</script></body></html>"""

class Door(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30

    def answer(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.answer((hymn_page() if self.path.startswith("/hymns") else PAGE).encode(), "text/html; charset=utf-8")

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 2000:
                raise ValueError
            msg = json.loads(self.rfile.read(size))
            reply = phone_says(msg if isinstance(msg, dict) else {})
        except (ValueError, TypeError):
            self.close_connection = True
            return self.send_error(400)
        self.answer(json.dumps(reply).encode(), "application/json")

    def log_message(self, *args):
        pass

def open_door():
    """Let phones in, and tell the website where to find this Pi."""
    try:
        server = ThreadingHTTPServer(("", PORT), Door)
    except OSError as e:
        print("The game can't start:", e)
        return
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    told = ""
    while True:
        me = my_address()
        if me and me != told:
            row = {"id": "ls|pi", "deck": "lightshow", "card": "pi", "person": "Pi", "skipped": False,
                   "note": json.dumps({"url": f"http://{me}:{PORT}/", "at": int(time.time() * 1000), "lights": about_lights()})}
            try:
                urllib.request.urlopen(urllib.request.Request(DATABASE.split("?")[0] + "?on_conflict=id", data=json.dumps(row).encode(), method="POST", headers={
                    "apikey": KEY, "Authorization": "Bearer " + KEY, "Content-Type": "application/json", "Prefer": "resolution=merge-duplicates,return=minimal"}), timeout=5).read()
                told = me
                print("Light Ball is ready for phones at http://" + me + ":" + str(PORT))
            except Exception:
                pass
        time.sleep(20)

ACTS["game"] = act_game

# ---------- CHRISTMAS HYMNS: the phone plays the music, the wall plays the same notes ----------
# Start here: https://home-hub-web-hoegh-home.vercel.app/hub/wall/hymns/
# HYMNS holds one verse of each: start, length (both in quarter beats), pitch, part (0 tune, 1 and 2 middle, 3 bass).
HYMNS = {
    "heaven": {"title": 'From Heaven Above to Earth I Come', "look": "falling", "lead": 0.6, "beat": 0.400000, "verse": 25.6, "gap": 0.4, "length": 56.7,
        "at": [0, 16, 32, 48], "words": (['From heaven above to earth I come', 'To bear good news to every home;', 'Glad tidings of great joy I bring,', 'Whereof I now will say and sing.'],
                  ['To you this night is born a child', 'Of Mary, chosen mother mild;', 'This little child, of lowly birth,', 'Shall be the joy of all the earth.']),
        "notes": [(0,8,50,3),(0,8,66,1),(0,8,69,1),(0,8,74,0),(8,8,57,3),(8,8,64,1),(8,8,69,1),(8,8,73,0),(16,8,56,3),(16,8,64,1),(16,8,71,0),(24,8,57,3),
            (24,8,64,1),(24,8,69,1),(24,8,73,0),(32,8,54,3),(32,8,62,1),(32,8,69,0),(40,8,55,3),(40,8,62,1),(40,8,67,1),(40,8,71,0),(48,8,52,3),(48,8,64,1),
            (48,8,67,1),(48,8,73,0),(56,8,50,3),(56,8,66,1),(56,8,69,1),(56,8,74,0),(64,8,62,3),(64,8,66,1),(64,8,69,1),(64,8,74,0),(72,8,59,3),(72,8,66,1),
            (72,8,71,1),(72,8,74,0),(80,8,62,3),(80,8,66,1),(80,8,69,0),(88,8,57,3),(88,8,61,3),(88,8,64,1),(88,8,69,0),(96,8,59,3),(96,8,62,1),(96,8,66,0),
            (104,8,54,3),(104,8,57,3),(104,8,62,1),(104,8,69,0),(112,8,52,3),(112,8,59,3),(112,8,64,1),(112,8,67,0),(120,8,54,3),(120,8,58,3),(120,8,61,1),
            (120,8,66,0),(128,8,59,3),(128,8,62,1),(128,8,66,0),(136,8,55,3),(136,8,62,1),(136,8,67,1),(136,8,71,0),(144,4,59,3),(144,8,64,1),(144,8,67,1),
            (144,8,71,0),(148,4,61,3),(152,8,62,3),(152,8,66,1),(152,8,69,0),(160,8,58,3),(160,8,64,3),(160,8,67,1),(160,8,73,0),(168,8,59,3),(168,8,62,3),
            (168,8,66,1),(168,8,74,0),(176,8,52,3),(176,8,64,1),(176,8,68,1),(176,8,71,0),(184,8,57,3),(184,8,61,3),(184,8,64,1),(184,8,69,0),(192,8,47,3),
            (192,8,62,3),(192,8,66,1),(192,8,74,0),(200,8,54,3),(200,8,57,3),(200,8,66,1),(200,8,73,0),(208,8,55,3),(208,8,62,1),(208,8,71,0),(216,8,50,3),
            (216,8,62,3),(216,8,66,1),(216,8,69,0),(224,8,51,3),(224,8,59,3),(224,8,66,1),(224,8,71,0),(232,8,52,3),(232,8,59,3),(232,8,64,1),(232,8,67,0),
            (240,8,45,3),(240,8,61,1),(240,8,64,0),(248,8,50,3),(248,8,54,3),(248,8,62,0),]},
    "adeste": {"title": 'O Come, All Ye Faithful', "look": "bars", "lead": 0.6, "beat": 0.625000, "verse": 50.0, "gap": 0.625, "length": 105.72,
        "at": [0, 9, 16, 33, 41, 48, 56, 64, 71], "words": (['O come, all ye faithful,', 'Joyful and triumphant,', 'O come ye, O come ye to Bethlehem;', 'Come and behold Him,', 'Born the King of angels;', 'O come, let us adore Him,', 'O come, let us adore Him,', 'O come, let us adore Him,', 'Christ the Lord.'],
                  ['Yea, Lord, we greet Thee,', 'Born this happy morning;', 'Jesus, to Thee be all glory given;', 'Word of the Father,', 'Now in flesh appearing;', 'O come, let us adore Him,', 'O come, let us adore Him,', 'O come, let us adore Him,', 'Christ the Lord.']),
        "notes": [(0,4,55,3),(0,4,59,2),(0,4,62,1),(0,4,67,0),(4,8,55,3),(4,8,59,2),(4,8,62,1),(4,8,67,0),(12,4,55,3),(12,4,59,2),(12,4,62,0),(12,4,62,1),
            (16,4,55,3),(16,4,59,2),(16,4,62,1),(16,4,67,0),(20,8,55,3),(20,8,60,2),(20,8,64,1),(20,8,69,0),(28,8,54,3),(28,8,57,2),(28,8,62,0),(28,8,62,1),
            (36,4,55,2),(36,4,55,3),(36,4,62,1),(36,4,71,0),(40,4,54,3),(40,4,57,2),(40,4,62,1),(40,4,69,0),(44,4,55,2),(44,4,55,3),(44,4,62,1),(44,4,71,0),
            (48,4,48,3),(48,4,55,2),(48,4,64,1),(48,4,72,0),(52,8,50,3),(52,8,55,2),(52,8,62,1),(52,8,71,0),(60,4,50,3),(60,4,54,2),(60,4,62,1),(60,4,69,0),
            (64,4,52,3),(64,4,55,2),(64,4,59,1),(64,4,67,0),(68,4,59,1),(68,8,52,3),(68,8,55,2),(68,8,67,0),(72,4,61,1),(76,4,50,3),(76,4,57,2),(76,4,62,1),
            (76,4,66,0),(80,4,45,3),(80,4,57,2),(80,4,61,1),(80,4,64,0),(84,4,50,3),(84,4,57,2),(84,4,66,0),(84,8,62,1),(88,4,47,3),(88,4,55,2),(88,4,67,0),
            (92,4,54,2),(92,4,54,3),(92,4,62,1),(92,4,69,0),(96,4,50,2),(96,4,55,3),(96,4,62,1),(96,4,71,0),(100,8,57,2),(100,8,62,1),(100,8,66,0),
            (100,14,57,3),(108,6,55,2),(108,6,61,1),(108,6,64,0),(114,2,54,2),(114,2,62,0),(114,2,62,1),(114,2,62,3),(116,16,54,2),(116,16,62,0),
            (116,16,62,1),(116,16,62,3),(132,8,59,2),(132,8,62,1),(132,8,71,3),(132,8,74,0),(140,2,64,1),(140,4,60,2),(140,4,69,3),(140,4,72,0),(142,2,66,1),
            (144,4,62,2),(144,4,67,1),(144,4,67,3),(144,4,71,0),(148,4,67,1),(148,8,60,2),(148,8,69,3),(148,8,72,0),(152,4,66,1),(156,8,62,2),(156,8,67,1),
            (156,8,67,3),(156,8,71,0),(164,4,62,1),(164,4,62,2),(164,4,66,3),(164,4,69,0),(168,4,55,2),(168,4,62,1),(168,4,67,3),(168,4,71,0),(172,4,59,2),
            (172,4,64,1),(172,4,64,3),(172,4,67,0),(176,4,60,2),(176,4,60,3),(176,4,64,1),(176,4,69,0),(180,8,57,2),(180,8,62,1),(180,8,62,3),(180,8,66,0),
            (188,4,54,2),(188,4,62,0),(188,4,62,1),(188,4,62,3),(192,4,59,2),(192,4,67,0),(196,4,59,2),(196,4,67,0),(196,28,62,1),(200,4,57,2),(200,4,66,0),
            (204,4,59,2),(204,4,67,0),(208,4,60,2),(208,4,69,0),(212,8,67,0),(212,12,59,2),(220,4,62,0),(224,4,55,2),(224,4,62,1),(224,4,71,0),(228,4,55,2),
            (228,4,62,1),(228,4,71,0),(232,4,54,2),(232,4,62,1),(232,4,69,0),(236,4,55,2),(236,4,62,1),(236,4,71,0),(240,4,57,2),(240,4,62,1),(240,4,72,0),
            (244,8,55,2),(244,8,62,1),(244,8,71,0),(252,4,54,2),(252,4,62,1),(252,4,69,0),(256,4,62,2),(256,4,67,1),(256,4,67,3),(256,4,71,0),(260,4,62,2),
            (260,4,66,1),(260,4,69,3),(260,4,72,0),(264,4,62,2),(264,4,67,1),(264,4,67,3),(264,4,71,0),(268,4,57,2),(268,4,62,1),(268,4,66,3),(268,4,69,0),
            (272,2,62,1),(272,4,57,2),(272,4,64,3),(272,4,67,0),(274,2,61,1),(276,4,62,3),(276,8,57,2),(276,8,62,1),(276,8,66,0),(280,4,60,3),(284,4,59,3),
            (284,4,62,1),(284,4,67,0),(284,8,55,2),(288,4,60,3),(288,4,64,1),(288,4,72,0),(292,8,55,2),(292,8,71,0),(292,14,62,1),(292,14,62,3),(300,6,54,2),
            (300,6,69,0),(306,2,55,2),(306,2,55,3),(306,2,59,1),(306,2,67,0),(308,12,55,2),(308,12,55,3),(308,12,59,1),(308,12,67,0),]},
    "manger": {"title": 'Away in a Manger', "look": "stars", "lead": 0.6, "beat": 0.652174, "verse": 31.304, "gap": 0.652, "length": 68.36,
        "at": [0, 6, 12, 18, 24, 30, 36, 42], "words": (['Away in a manger,', 'No crib for a bed,', 'The little Lord Jesus', 'Laid down His sweet head.', 'The stars in the sky', 'Looked down where He lay,', 'The little Lord Jesus,', 'Asleep on the hay.'],
                  ['The cattle are lowing,', 'The poor Baby wakes,', 'But little Lord Jesus,', 'No crying He makes.', 'I love Thee, Lord Jesus;', 'Look down from the sky,', 'And stay by my cradle', 'Till morning is nigh.']),
        "notes": [(0,4,72,0),(4,6,72,0),(4,12,41,3),(4,12,60,1),(4,12,65,1),(10,2,70,0),(12,4,69,0),(16,6,69,0),(16,12,41,3),(16,12,60,1),(16,12,65,1),
            (22,2,67,0),(24,4,65,0),(28,4,65,0),(28,12,46,3),(28,12,62,1),(28,12,65,1),(32,4,64,0),(36,4,62,0),(40,8,60,0),(40,12,41,3),(40,12,60,1),
            (40,12,65,1),(48,4,60,0),(52,6,60,0),(52,12,48,3),(52,12,64,1),(52,12,70,1),(58,2,62,0),(60,4,60,0),(64,4,60,0),(64,12,48,3),(64,12,64,1),
            (64,12,70,1),(68,4,67,0),(72,4,64,0),(76,4,62,0),(76,12,41,3),(76,12,60,1),(76,12,65,1),(80,4,60,0),(84,4,65,0),(88,8,69,0),(88,12,41,3),
            (88,12,60,1),(88,12,65,1),(96,4,72,0),(100,6,72,0),(100,12,41,3),(100,12,60,1),(100,12,65,1),(106,2,70,0),(108,4,69,0),(112,6,69,0),(112,12,41,3),
            (112,12,60,1),(112,12,65,1),(118,2,67,0),(120,4,65,0),(124,4,65,0),(124,12,46,3),(124,12,62,1),(124,12,65,1),(128,4,64,0),(132,4,62,0),
            (136,8,60,0),(136,12,41,3),(136,12,60,1),(136,12,65,1),(144,4,60,0),(148,6,70,0),(148,12,48,3),(148,12,64,1),(148,12,70,1),(154,2,69,0),
            (156,4,67,0),(160,4,69,0),(160,12,41,3),(160,12,60,1),(160,12,65,1),(164,4,67,0),(168,4,65,0),(172,4,67,0),(172,12,48,3),(172,12,64,1),
            (172,12,70,1),(176,4,62,0),(180,4,64,0),(184,8,41,3),(184,8,60,1),(184,8,65,0),(184,8,65,1),]},
    "hark": {"title": 'Hark! The Herald Angels Sing', "look": "bars", "lead": 0.6, "beat": 0.576923, "verse": 46.154, "gap": 0.577, "length": 97.98,
        "at": [0, 8, 16, 24, 32, 40, 48, 56, 64, 72], "words": (['Hark! The herald angels sing,', '“Glory to the newborn King;', 'Peace on earth, and mercy mild,', 'God and sinners reconciled!”', 'Joyful, all ye nations, rise,', 'Join the triumph of the skies;', 'With the angelic host proclaim,', '“Christ is born in Bethlehem!”', 'Hark! The herald angels sing,', '“Glory to the newborn King!”'],
                  ['Christ, by highest heaven adored,', 'Christ, the everlasting Lord,', 'Late in time behold Him come,', "Offspring of a virgin's womb.", 'Veiled in flesh the Godhead see;', 'Hail the incarnate Deity,', 'Pleased as man with man to dwell,', 'Jesus, our Immanuel!', 'Hark! The herald angels sing,', '“Glory to the newborn King!”']),
        "notes": [(0,4,53,3),(0,4,57,2),(0,4,60,0),(0,4,60,1),(4,4,53,3),(4,4,57,2),(4,4,60,1),(4,4,65,0),(8,4,53,3),(8,6,57,2),(8,6,60,1),(8,6,65,0),
            (12,4,48,3),(14,2,55,2),(14,2,60,1),(14,2,64,0),(16,4,45,3),(16,4,53,2),(16,4,60,1),(16,4,65,0),(20,4,41,3),(20,4,60,2),(20,4,65,1),(20,4,69,0),
            (24,4,65,1),(24,4,69,0),(24,8,48,3),(24,8,60,2),(28,4,64,1),(28,4,67,0),(32,4,45,3),(32,4,60,2),(32,4,65,1),(32,4,72,0),(36,4,45,3),(36,4,60,2),
            (36,4,64,1),(36,4,72,0),(40,4,46,3),(40,4,62,1),(40,4,62,2),(40,6,72,0),(44,4,46,3),(44,4,62,2),(44,4,67,1),(46,2,70,0),(48,4,48,3),(48,4,60,2),
            (48,4,65,1),(48,4,69,0),(52,4,48,3),(52,4,60,2),(52,4,64,1),(52,4,67,0),(56,8,53,3),(56,8,60,2),(56,8,65,1),(56,8,69,0),(64,4,53,3),(64,4,57,2),
            (64,4,60,0),(64,4,60,1),(68,4,53,3),(68,4,57,2),(68,4,60,1),(68,4,65,0),(72,4,53,3),(72,6,57,2),(72,6,60,1),(72,6,65,0),(76,4,48,3),(78,2,55,2),
            (78,2,60,1),(78,2,64,0),(80,4,50,3),(80,4,53,2),(80,4,57,1),(80,4,65,0),(84,4,48,3),(84,4,60,2),(84,4,65,1),(84,4,69,0),(88,4,69,0),(88,6,47,3),
            (88,8,62,2),(88,8,65,1),(92,4,67,0),(94,2,43,3),(96,4,45,3),(96,4,60,2),(96,4,64,1),(96,4,72,0),(100,4,47,3),(100,4,62,1),(100,4,62,2),
            (100,4,67,0),(104,4,48,3),(104,6,60,2),(104,6,64,1),(104,6,67,0),(108,4,40,3),(108,4,52,3),(110,2,55,2),(110,2,60,1),(110,2,64,0),(112,4,41,3),
            (112,4,57,2),(112,4,60,1),(112,4,64,0),(116,4,43,3),(116,4,53,2),(116,4,59,1),(116,4,62,0),(120,8,48,3),(120,8,52,2),(120,8,60,0),(120,8,60,1),
            (128,4,60,1),(128,4,60,2),(128,4,60,3),(128,4,72,0),(132,4,60,1),(132,4,60,2),(132,4,60,3),(132,4,72,0),(136,4,60,1),(136,4,60,2),(136,4,60,3),
            (136,4,72,0),(140,4,57,3),(140,4,60,2),(140,4,65,0),(140,4,65,1),(144,4,52,3),(144,4,60,2),(144,4,67,1),(144,4,70,0),(148,4,53,3),(148,4,60,2),
            (148,4,65,1),(148,4,69,0),(152,4,65,1),(152,4,69,0),(152,8,48,3),(152,8,60,2),(156,4,64,1),(156,4,67,0),(160,4,60,1),(160,4,60,2),(160,4,60,3),
            (160,4,72,0),(164,4,60,1),(164,4,60,2),(164,4,60,3),(164,4,72,0),(168,4,60,1),(168,4,60,2),(168,4,60,3),(168,4,72,0),(172,4,57,3),(172,4,60,2),
            (172,4,65,0),(172,4,65,1),(176,4,52,3),(176,4,60,2),(176,4,67,1),(176,4,70,0),(180,4,53,3),(180,4,60,2),(180,4,65,1),(180,4,69,0),(184,4,65,1),
            (184,4,69,0),(184,8,48,3),(184,8,60,2),(188,4,64,1),(188,4,67,0),(192,4,46,3),(192,4,62,2),(192,4,70,1),(192,4,74,0),(196,4,46,3),(196,4,62,2),
            (196,4,70,1),(196,4,74,0),(200,4,46,3),(200,4,62,2),(200,4,70,1),(200,4,74,0),(204,4,46,3),(204,4,62,2),(204,4,69,1),(204,4,72,0),(208,4,46,3),
            (208,4,62,2),(208,4,67,1),(208,4,70,0),(212,4,50,3),(212,4,60,2),(212,4,66,1),(212,4,69,0),(216,8,55,3),(216,8,58,2),(216,8,67,1),(216,8,70,0),
            (224,4,58,3),(224,4,60,2),(224,4,64,1),(224,4,67,0),(228,2,69,0),(228,4,58,3),(228,4,60,2),(228,4,64,1),(230,2,70,0),(232,4,57,3),(232,6,60,2),
            (232,6,65,1),(232,6,72,0),(236,4,53,3),(238,2,57,2),(238,2,60,1),(238,2,65,0),(240,4,48,3),(240,4,57,2),(240,4,60,1),(240,4,65,0),(244,4,48,3),
            (244,4,60,2),(244,4,64,1),(244,4,67,0),(248,8,53,3),(248,8,60,2),(248,8,65,1),(248,8,69,0),(256,4,58,2),(256,4,62,2),(256,4,70,1),(256,6,74,0),
            (256,20,46,3),(260,4,58,2),(260,4,62,2),(260,4,70,1),(262,2,74,0),(264,4,58,2),(264,4,62,2),(264,4,70,1),(264,4,74,0),(268,4,57,2),(268,4,60,2),
            (268,4,69,1),(268,4,72,0),(272,4,55,2),(272,4,58,2),(272,4,67,1),(272,4,70,0),(276,4,50,3),(276,4,54,2),(276,4,57,2),(276,4,66,1),(276,4,69,0),
            (280,4,55,3),(280,8,58,2),(280,8,67,1),(280,8,70,0),(284,4,53,3),(288,4,52,3),(288,4,60,1),(288,4,60,2),(288,4,67,0),(292,2,69,0),(292,4,58,3),
            (292,4,60,2),(292,4,64,1),(294,2,70,0),(296,4,57,3),(296,6,60,2),(296,6,65,1),(296,6,72,0),(300,4,53,3),(302,2,57,2),(302,2,65,0),(302,2,65,1),
            (304,4,48,3),(304,4,57,2),(304,4,60,1),(304,4,65,0),(308,4,48,3),(308,4,58,2),(308,4,60,1),(308,4,67,0),(312,8,53,3),(312,8,57,2),(312,8,60,1),
            (312,8,65,0),]},
    "silent": {"title": 'Silent Night', "look": "stars", "lead": 0.6, "beat": 0.869565, "verse": 31.304, "gap": 1.304, "length": 69.01,
        "at": [0, 6, 12, 18, 24, 30], "words": (['Silent night, holy night!', 'All is calm, all is bright', 'Round yon virgin mother and child.', 'Holy Infant, so tender and mild,', 'Sleep in heavenly peace,', 'Sleep in heavenly peace.'],
                  ['Silent night, holy night!', "Son of God, love's pure light", 'Radiant beams from Thy holy face', 'With the dawn of redeeming grace,', 'Jesus, Lord, at Thy birth,', 'Jesus, Lord, at Thy birth.']),
        "notes": [(0,3,64,1),(0,3,67,0),(0,12,48,3),(3,1,65,1),(3,1,69,0),(4,2,64,1),(4,2,67,0),(6,6,60,1),(6,6,64,0),(12,3,64,1),(12,3,67,0),(12,12,48,3),
            (15,1,65,1),(15,1,69,0),(16,2,64,1),(16,2,67,0),(18,6,60,1),(18,6,64,0),(24,3,65,1),(24,4,74,0),(24,12,43,3),(27,1,64,1),(28,2,65,1),(28,2,74,0),
            (30,6,62,1),(30,6,71,0),(36,3,64,1),(36,4,72,0),(36,12,48,3),(39,1,62,1),(40,2,64,1),(40,2,72,0),(42,6,64,1),(42,6,67,0),(48,4,65,1),(48,4,69,0),
            (48,12,41,3),(52,2,65,1),(52,2,69,0),(54,3,69,1),(54,3,72,0),(57,1,67,1),(57,1,71,0),(58,2,65,1),(58,2,69,0),(60,3,64,1),(60,3,67,0),(60,12,48,3),
            (63,1,65,1),(63,1,69,0),(64,2,64,1),(64,2,67,0),(66,6,60,1),(66,6,64,0),(72,4,65,1),(72,4,69,0),(72,12,41,3),(76,2,65,1),(76,2,69,0),(78,3,69,1),
            (78,3,72,0),(81,1,67,1),(81,1,71,0),(82,2,65,1),(82,2,69,0),(84,3,64,1),(84,3,67,0),(84,12,48,3),(87,1,65,1),(87,1,69,0),(88,2,64,1),(88,2,67,0),
            (90,6,60,1),(90,6,64,0),(96,3,62,1),(96,4,74,0),(96,12,43,3),(99,1,62,1),(100,2,62,1),(100,2,74,0),(102,3,65,1),(102,3,77,0),(105,1,64,1),
            (105,1,74,0),(106,2,62,1),(106,2,71,0),(108,6,64,1),(108,6,72,0),(108,12,48,3),(114,6,67,1),(114,6,76,0),(120,3,64,1),(120,3,72,0),(120,6,48,3),
            (123,1,64,1),(123,1,67,0),(124,2,60,1),(124,2,64,0),(126,3,64,1),(126,3,67,0),(126,6,48,3),(129,1,62,1),(129,1,65,0),(130,2,59,1),(130,2,62,0),
            (132,12,48,3),(132,12,60,0),(132,12,60,1),]},
    "joy": {"title": 'Joy to the World', "look": "bursts", "lead": 0.6, "beat": 0.714286, "verse": 28.571, "gap": 0.714, "length": 62.96,
        "at": [0, 7.5, 15.5, 19.5, 23.5, 27.5, 31.5], "words": (['Joy to the world, the Lord is come!', 'Let earth receive her King;', 'Let every heart', 'Prepare Him room,', 'And heaven and nature sing,', 'And heaven and nature sing,', 'And heaven, and heaven and nature sing.'],
                  ['Joy to the earth, the Savior reigns!', 'Let men their songs employ,', 'While fields and floods,', 'Rocks, hills, and plains', 'Repeat the sounding joy,', 'Repeat the sounding joy,', 'Repeat, repeat the sounding joy.']),
        "notes": [(0,4,50,3),(0,4,62,2),(0,4,66,1),(0,4,74,0),(4,3,50,3),(4,3,62,2),(4,3,69,1),(4,3,73,0),(7,1,50,3),(7,1,62,2),(7,1,67,1),(7,1,71,0),
            (8,6,50,3),(8,6,62,2),(8,6,66,1),(8,6,69,0),(14,2,43,3),(14,2,59,2),(14,2,64,1),(14,2,67,0),(16,4,45,3),(16,4,62,1),(16,4,66,0),(16,6,57,2),
            (20,4,45,3),(20,4,61,1),(20,4,64,0),(22,2,55,2),(24,6,50,2),(24,6,50,3),(24,6,62,0),(24,6,62,1),(30,2,54,3),(30,2,62,2),(30,2,69,0),(30,2,69,1),
            (32,6,55,3),(32,6,62,2),(32,6,67,1),(32,6,71,0),(38,2,55,3),(38,2,62,2),(38,2,67,1),(38,2,71,0),(40,6,57,2),(40,6,57,3),(40,6,64,1),(40,6,73,0),
            (46,2,57,2),(46,2,57,3),(46,2,64,1),(46,2,73,0),(48,14,50,3),(48,14,57,2),(48,14,66,1),(48,14,74,0),(62,2,66,1),(62,2,74,0),(64,2,66,1),
            (64,2,74,0),(64,4,38,3),(66,2,69,1),(66,2,73,0),(68,2,67,1),(68,2,71,0),(70,2,66,1),(70,2,69,0),(72,3,66,1),(72,3,69,0),(72,4,38,3),(75,1,64,1),
            (75,1,67,0),(76,2,62,1),(76,2,66,0),(78,2,66,1),(78,2,74,0),(80,2,66,1),(80,2,74,0),(80,4,38,3),(82,2,69,1),(82,2,73,0),(84,2,67,1),(84,2,71,0),
            (86,2,66,1),(86,2,69,0),(88,3,66,1),(88,3,69,0),(88,4,38,3),(91,1,64,1),(91,1,67,0),(92,2,62,1),(92,2,66,0),(94,2,62,1),(94,2,66,0),(96,2,62,1),
            (96,2,66,0),(98,2,62,1),(98,2,66,0),(100,2,62,1),(100,2,66,0),(102,1,62,1),(102,1,66,0),(102,2,50,3),(102,2,57,2),(103,1,64,1),(103,1,67,0),
            (104,2,50,3),(104,2,57,2),(104,6,66,1),(104,6,69,0),(106,2,50,3),(106,2,57,2),(108,2,50,3),(108,2,57,2),(110,1,64,1),(110,1,67,0),(110,2,50,3),
            (110,2,57,2),(111,1,62,1),(111,1,66,0),(112,2,61,1),(112,2,64,0),(112,6,57,3),(112,22,57,2),(114,2,61,1),(114,2,64,0),(116,2,61,1),(116,2,64,0),
            (118,1,61,1),(118,1,64,0),(118,2,45,3),(119,1,62,1),(119,1,66,0),(120,2,45,3),(120,6,64,1),(120,6,67,0),(122,2,45,3),(124,2,45,3),(126,1,62,1),
            (126,1,66,0),(126,2,45,3),(127,1,61,1),(127,1,64,0),(128,2,62,1),(128,2,66,0),(128,6,50,3),(130,4,66,1),(130,4,74,0),(134,2,50,3),(134,2,62,2),
            (134,2,67,1),(134,2,71,0),(136,3,66,1),(136,3,69,0),(136,6,50,3),(136,6,62,2),(139,1,64,1),(139,1,67,0),(140,2,62,1),(140,2,66,0),(142,2,43,3),
            (142,2,59,2),(142,2,64,1),(142,2,67,0),(144,4,45,3),(144,4,57,2),(144,4,62,1),(144,4,66,0),(148,2,57,2),(148,4,45,3),(148,4,61,1),(148,4,64,0),
            (150,2,55,2),(152,8,50,3),(152,8,54,2),(152,8,62,0),(152,8,62,1),]},
}
HYMN = {"song": None, "zero": 0.0, "go": False, "heard": 0.0}
PARTS = {0: (255, 190, 0), 1: (255, 0, 0), 2: (0, 255, 0), 3: (0, 70, 255)}      # gold, red, green, blue

def hymn_notes(name):
    """Every note of both verses in seconds: (start, length, column by pitch, pitch 0 to 1, part)."""
    h = HYMNS[name]
    low, high = min(n[2] for n in h["notes"]), max(n[2] for n in h["notes"])
    tune = [n[2] for n in h["notes"] if n[3] == 0]
    out = []
    for verse in (0, 1):
        for start, length, pitch, part in h["notes"]:
            a, b = (min(tune), max(tune)) if part == 0 else (low, high)
            up = (pitch - a) / (b - a)
            out.append((h["lead"] + verse * (h["verse"] + h["gap"]) + start / 4 * h["beat"], length / 4 * h["beat"], round(up * (WIDTH - 1)), up, part))
    return sorted(out)

def glow(pic, x, y, color, part=1.0):
    """Add light to one spot, keeping the brighter of old and new."""
    if 0 <= x < WIDTH and 0 <= y < HEIGHT and part > 0:
        pic[y][x] = [max(old, new * min(1, part)) for old, new in zip(pic[y][x], color)]

def sky(pic, t, strength):
    """Quiet stars that slowly twinkle."""
    for n in range(16):
        x, y = (n * 7 + 3) % WIDTH, (n * 11 + n // 5) % HEIGHT
        glow(pic, x, y, (90, 110, 255), strength * (0.35 + 0.3 * math.sin(t * (0.5 + n % 5 * 0.13) + n * 2.1)))

def look_stars(pic, t, notes):
    """The tune is a gold star that leaves a trail across the night sky."""
    sky(pic, t, 0.8)
    for start, length, x, up, part in notes:
        age = t - start
        if part == 0 and 0 <= age < length + 1.6:
            y = round((1 - up) * (HEIGHT - 1))
            bright = 1 if age < length else 0.55 * (1 - (age - length) / 1.6)
            glow(pic, x, y, PARTS[0], bright)
            if age < length:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    glow(pic, x + dx, y + dy, (150, 90, 0), 0.5 * max(0, 1 - age / 1.2))
        elif part == 3 and 0 <= age < length:
            glow(pic, x, HEIGHT - 1, PARTS[3], 0.5)

def look_bars(pic, t, notes):
    """All four parts sing at once: low notes on the left, high notes on the right."""
    for start, length, x, up, part in notes:
        age = t - start
        if 0 <= age < length + 0.25:
            fade_out = 1 if age < length else 1 - (age - length) / 0.25
            tall = (HEIGHT if part == 0 else 4) - min(2, age * 2.5)
            for dx, cut in ((0, 0), (-1, 1.6), (1, 1.6)):
                for n in range(HEIGHT):
                    glow(pic, x + dx, HEIGHT - 1 - n, PARTS[part], fade_out * min(1, tall - cut - n) * (1 if dx == 0 else 0.45))

def look_bursts(pic, t, notes):
    """Every note of the tune throws a ring of light."""
    for start, length, x, up, part in notes:
        age = t - start
        if part == 0 and 0 <= age < 0.9:
            cy, size = (1 - up) * (HEIGHT - 1), age * 9
            color = [int(c, 16) for c in (lambda s: (s[0:2], s[2:4], s[4:6]))(rainbow(round(up * 20) + int(start)))]
            for y in range(HEIGHT):
                for px in range(WIDTH):
                    near = 1 - abs(math.hypot(px - x, y - cy) - size) / 1.1
                    if near > 0:
                        glow(pic, px, y, color, near * (1 - age / 0.9))
        if part == 0 and 0 <= age < length:
            glow(pic, x, round((1 - up) * (HEIGHT - 1)), (255, 255, 255))
        elif part == 3 and 0 <= age < length:
            for dx in (-1, 0, 1):
                glow(pic, x + dx, HEIGHT - 1, PARTS[1 if int(start) % 2 else 2], 0.7)

def look_falling(pic, t, notes):
    """From heaven above: each note of the tune comes down and lands."""
    sky(pic, t, 0.35)
    for start, length, x, up, part in notes:
        if part != 0:
            continue
        age = t - start
        if -0.75 <= age < 0:                                 # on the way down, landing right on the beat
            where = (age + 0.75) / 0.75 * (HEIGHT - 1)
            for n in range(3):
                glow(pic, x, round(where) - n, (255, 235, 180), (1, 0.4, 0.15)[n])
        elif 0 <= age < 3:
            for dx in range(-2, 3):
                glow(pic, x + dx, HEIGHT - 1, PARTS[0], (1 - age / 3) * (1 - abs(dx) * 0.38))
            glow(pic, x, HEIGHT - 2, PARTS[0], 0.6 * (1 - age * 2))

LOOKS = {"stars": look_stars, "bars": look_bars, "bursts": look_bursts, "falling": look_falling}

def hymn_picture(name, t, notes):
    h, pic = HYMNS[name], [[(0, 0, 0)] * WIDTH for _ in range(HEIGHT)]
    last = h["lead"] + 2 * h["verse"] + h["gap"]
    if t < last:
        LOOKS[h["look"]](pic, t, [n for n in notes if n[0] - 0.8 <= t < n[0] + n[1] + 3])
    else:                                                    # the last chord: a gold star
        for y, row in enumerate(star_picture()):
            for x, color in enumerate(row):
                if color != OFF:
                    glow(pic, x, y, PARTS[0], min(1, 0.3 + (t - last)))
    return [["%02X%02X%02X" % tuple(int(c) for c in spot) for spot in row] for row in pic]

def hymn_says(msg):
    """The phone reports what it is playing and how far along it is."""
    song, at = msg.get("song"), msg.get("at")
    if song in HYMNS and isinstance(at, (int, float)):
        with LOCK:
            zero, go = time.time() - at, bool(msg.get("go"))
            if HYMN["song"] != song or not HYMN["go"] or abs(zero - HYMN["zero"]) > 0.25:
                HYMN["zero"] = zero
            else:
                HYMN["zero"] += 0.25 * (zero - HYMN["zero"])             # small slips are eased in, so the lights never jump
            fresh = go and not HYMN["go"]
            HYMN.update(song=song, go=go, heard=time.time())
            if fresh and WANT["act"] != "hymns":
                choose("hymns")
    return {"act": WANT["act"]}

def act_hymns():
    """Follow the phone. Goes back to the names after 2 quiet minutes."""
    ready, notes, quiet = None, [], time.time()
    while True:
        name, t = HYMN["song"], time.time() - HYMN["zero"]
        if HYMN["go"] and name and t < HYMNS[name]["length"] + 1:
            if ready != name:
                ready, notes = name, hymn_notes(name)
            quiet = time.time()
            yield hymn_picture(name, t, notes), 0.03
        else:
            HYMN["go"] = False
            if time.time() - quiet > 120:
                choose("names")
            pic = [[(0, 0, 0)] * WIDTH for _ in range(HEIGHT)]
            sky(pic, time.time() % 10000, 1)
            yield [["%02X%02X%02X" % tuple(int(c) for c in spot) for spot in row] for row in pic], 0.06

ACTS["hymns"] = act_hymns

HYMN_PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>Christmas hymns</title>
<style>*{box-sizing:border-box}body{margin:0;background:#0b1226;color:#fdf8ea;font:19px/1.4 system-ui,"Segoe UI",sans-serif;padding:max(16px,env(safe-area-inset-top)) 14px 40px}main{max-width:620px;margin:0 auto}h1{font-size:31px;margin:2px 0 10px}audio{width:100%}
#words{background:#141d3a;border-radius:16px;padding:18px 14px;margin:12px 0;text-align:center;min-height:142px;display:flex;flex-direction:column;justify-content:center;gap:8px}#line{font-size:27px;font-weight:700;line-height:1.25;color:#ffd76a}#next{color:#aeb8d6}
button{font:600 20px system-ui,"Segoe UI",sans-serif;color:#fff;background:#1c2748;border:1px solid #46558a;border-radius:14px;min-height:58px;padding:8px 16px;cursor:pointer}.song{display:block;width:100%;text-align:left;margin:8px 0}.on{background:#ffc000;border-color:#ffc000;color:#221800}#all{width:100%;background:#1f9d49;border-color:#1f9d49;font-size:23px}
#fix{display:flex;gap:10px;align-items:center;margin:8px 0}#fix button{flex:1;font-size:17px}#fix span{min-width:92px;text-align:center}p{color:#cbd3ea;margin:10px 0}#msg{color:#ffb3a8;min-height:1.4em}h2{font-size:20px;margin:24px 0 4px}
@media(orientation:landscape) and (max-height:520px){main{max-width:none}.playing h1,.playing #all{display:none}.playing{padding-top:8px}.playing #words{min-height:calc(100vh - 16px);min-height:calc(100dvh - 16px);margin:0 0 12px;gap:4vh}.playing #line{font-size:min(7.4vw,19vh)}.playing #next{font-size:min(4.2vw,10vh)}}</style></head><body><main>
<h1>Christmas hymns</h1><button id="all">Play them all</button><div id="words"><div id="line">Pick a hymn</div><div id="next">The words show up here so everyone can sing.</div></div><audio id="a" controls preload="none"></audio><p id="msg"></p><div id="list"></div>
<h2>Do the lights match the music?</h2><div id="fix"><button id="early">Lights sooner</button><span id="off"></span><button id="late">Lights later</button></div><p>A wireless speaker plays a little late. If the lights run ahead of the sound, tap <b>Lights later</b>.</p><h2>Words on the TV</h2><p>Use <b>Screen Mirroring</b> in Control Center, then turn the phone sideways. The words fill the screen.</p></main>
<script>const H=__HYMNS__,SITE="https://home-hub-web-hoegh-home.vercel.app/hub/wall/hymns/",$=i=>document.getElementById(i),a=$("a"),K=Object.keys(H);let cur=null,all=false,off=0,bad=0;try{off=+localStorage.getItem("hymnoff")||0}catch(e){}
function shown(){$("off").textContent=off?(off>0?"+":"−")+Math.abs(off).toFixed(1)+" sec":"No change"}shown();
async function tell(){if(!cur)return;try{const c=new AbortController(),k=setTimeout(()=>c.abort(),3000);await fetch("/say",{method:"POST",body:JSON.stringify({do:"hymn",song:cur,at:a.currentTime-off,go:!a.paused&&!a.ended}),signal:c.signal});clearTimeout(k);bad=0}catch(e){bad++}$("msg").textContent=bad>2?"Can't reach the wall. Is this phone on the same WiFi as the Pi?":""}
function play(k){cur=k;document.body.classList.add("playing");a.src=SITE+k+".m4a";const p=a.play();if(p)p.catch(()=>{$("msg").textContent="Tap the play button to start."});if("mediaSession"in navigator&&window.MediaMetadata)navigator.mediaSession.metadata=new MediaMetadata({title:H[k].title,artist:"The light wall"});document.querySelectorAll(".song").forEach(b=>b.classList.toggle("on",b.dataset.k===k))}
K.forEach(k=>{const b=document.createElement("button");b.className="song";b.dataset.k=k;b.textContent=H[k].title;b.onclick=()=>{all=false;play(k);scrollTo({top:0,behavior:"smooth"})};$("list").append(b)});$("all").onclick=()=>{all=true;play(K[0])};
for(const e of["playing","pause","seeked","ended"])a.addEventListener(e,tell);a.addEventListener("ended",()=>{const n=K.indexOf(cur)+1;if(all&&n<K.length)play(K[n]);else all=false});a.addEventListener("error",()=>{if(cur)$("msg").textContent="The music didn't load. This phone needs internet too."});setInterval(()=>{if(cur&&!a.paused)tell()},1000);
$("early").onclick=()=>{off=Math.max(-3,Math.round((off-.1)*10)/10);save()};$("late").onclick=()=>{off=Math.min(3,Math.round((off+.1)*10)/10);save()};function save(){shown();try{localStorage.setItem("hymnoff",off)}catch(e){}tell()}
setInterval(()=>{if(!cur)return;const w=H[cur].words,t=a.currentTime+.25;let i=-1;while(i+1<w.length&&w[i+1][0]<=t)i++;$("line").textContent=i<0?H[cur].title:w[i][1];$("next").textContent=i+1<w.length?w[i+1][1]:""},120);
</script></body></html>"""

def hymn_page():
    words = {}
    for k, h in HYMNS.items():
        lines = [[round(h["lead"] + v * (h["verse"] + h["gap"]) + beat * h["beat"], 2), text] for v in (0, 1) for beat, text in zip(h["at"], h["words"][v])]
        words[k] = {"title": h["title"], "words": lines}
    return HYMN_PAGE.replace("__HYMNS__", json.dumps(words))

def about_lights():
    """What can this light controller do? Goes to Claude with the Pi's address."""
    try:
        info = json.load(urllib.request.urlopen(LIGHTS + "/json/info", timeout=4))
        return {k: info.get(k) for k in ("ver", "arch", "brand", "product", "fxcount", "leds")} | {"extras": list((info.get("u") or {}).keys())[:12]}
    except Exception:
        return {}


if __name__ == "__main__":
    find_lights()
    try:
        read_phone()
    except Exception:
        print("Can't reach the phone remote yet. Playing the names.")
    if not WANT["key"]:
        print("Row test first: every row should fill from left to right.")
        test_rows()
    threading.Thread(target=listen, daemon=True).start()
    threading.Thread(target=open_door, daemon=True).start()
    print("The show is on. Kyle's phone picks the act. Ctrl+C stops it.")
    run()
