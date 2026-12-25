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
WANT = {"act": "names", "key": 0}       # what the phone asked for last
DRAWINGS = []                           # family drawings, newest first
playing = 0

PAINT = {".": OFF, "R": RED, "G": GREEN, "Y": YELLOW, "B": BLUE, "W": WHITE, "O": "FF5000", "P": "FF20A0", "V": "8000FF"}

class NextAct(Exception):
    """The phone asked for something new."""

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
    global DRAWINGS
    ask = urllib.request.Request(DATABASE, headers={"apikey": KEY, "Authorization": "Bearer " + KEY})
    fresh, now = [], time.time()
    for row in json.load(urllib.request.urlopen(ask, timeout=5)):
        try:
            note = json.loads(row["note"])
            if now - note["t"] / 1000 > TOO_OLD:
                continue
            if row["id"] == "ls|remote":
                WANT.update(act=note["act"], key=note["t"])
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
        show(pic)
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
    print("The show is on. Kyle's phone picks the act. Ctrl+C stops it.")
    run()
