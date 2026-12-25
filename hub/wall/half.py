# THE FIRST HALF: 15 across x 6 down = 90 lights, on one 48 x 24 board lying on its side.
# Shows the time, Grandpa's binary clock and a message, over and over. Ctrl+C stops it.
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

def run_clock(picture):
    end = time.time() + SECONDS
    while time.time() < end:
        show(picture(time.localtime()))
        time.sleep(1 - time.time() % 1)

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

def star():
    pic = blank()
    for y, row in enumerate(STAR):
        for x, dot in enumerate(row):
            if dot == "#":
                pic[y][x + (WIDTH - 7) // 2] = YELLOW
    show(pic)
    time.sleep(5)

def scroll(text):
    colors = word_colors(text)
    length = sum(len(FONT.get(c, FONT[" "]).split()[0]) + 1 for c in text)
    for step in range(WIDTH + length):
        pic, x = blank(), WIDTH - step
        for n, c in enumerate(text):
            draw(pic, c, x, colors[n])
            x += len(FONT.get(c, FONT[" "]).split()[0]) + 1
        show(pic)
        time.sleep(0.09)

if __name__ == "__main__":
    find_lights()
    print("Row test first: every row should fill from left to right.")
    test_rows()
    print("Now the show: clock, Grandpa's binary clock, message. Ctrl+C stops it.")
    turn = 0
    while True:
        run_clock(clock_picture)
        run_clock(binary_picture)
        for _ in range(NAMES_PER_CLOCK):
            name = NAMES[turn % len(NAMES)]
            turn += 1
            print("Now showing:", name)
            scroll(MESSAGE.replace("{NAME}", name).upper())
            star()
            if turn % len(NAMES) == 0:                     # that was the last name
                scroll(ENDING.upper())
                star()
