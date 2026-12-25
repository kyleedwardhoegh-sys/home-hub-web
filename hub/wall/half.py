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
        (show_fast if act == "game" else show)(pic)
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
        self.answer(PAGE.encode(), "text/html; charset=utf-8")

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
                   "note": json.dumps({"url": f"http://{me}:{PORT}/", "at": int(time.time() * 1000)})}
            try:
                urllib.request.urlopen(urllib.request.Request(DATABASE.split("?")[0] + "?on_conflict=id", data=json.dumps(row).encode(), method="POST", headers={
                    "apikey": KEY, "Authorization": "Bearer " + KEY, "Content-Type": "application/json", "Prefer": "resolution=merge-duplicates,return=minimal"}), timeout=5).read()
                told = me
                print("Light Ball is ready for phones at http://" + me + ":" + str(PORT))
            except Exception:
                pass
        time.sleep(20)

ACTS["game"] = act_game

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
