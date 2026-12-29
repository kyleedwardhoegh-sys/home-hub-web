# THE BIG WALL: up to 5 strands (470 lights) on the 31 x 15 board, holes 1.5 in apart.
# See every act and arrangement first: https://home-hub-web-hoegh-home.vercel.app/hub/wall/designs/
# Plain start:  python3 big.py          Ctrl+C stops it.
#   --strands 1   only light the first strand (use this while adding strands one at a time)
#   --watts       strand 1 all white and nothing else, for the watt meter test
#   --act wires   every strand a different color, to check the wiring
# half.py is still the program for the first board (90 lights). This one does not replace it.
import colorsys
import json
import math
import os
import random
import socket
import struct
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

LAYOUT = "A"            # A = 25 x 15, B = 31 x 15 (needs a 5th strand), C = 31 x 12, D = 16 x 8 spread out
STRANDS = 4             # how many strands are plugged in
BRIGHT = 60             # 0 to 255
BRIGHT_TOP = 90         # do not raise this until the watt meter test is done
PER_STRAND = 94
LOOP = 10               # every act repeats after this many seconds
AUTO = ["names", "targets", "score", "zones", "pictures", "pong", "memory", "clock", "fireworks", "message", "rainbow"]

# ---------- THE ARRANGEMENTS: which light is where ----------
# Light 0 is at the top right, seen from the front. The cord snakes: one row over, the next row back.
def snake(w, h):
    return [(x, y) for y in range(h) for x in (range(w - 1, -1, -1) if y % 2 == 0 else range(w))]

def full_board():
    """Strands 1 to 4 fill the middle exactly like A. Strand 5 does the 3 columns on each side, so no light has to move."""
    middle = [(x + 3, y) for x, y in snake(25, 15)]
    left = [(x, y) for n, y in enumerate(range(14, -1, -1)) for x in ((2, 1, 0) if n % 2 == 0 else (0, 1, 2))]
    right = [(x, y) for n, y in enumerate(range(15)) for x in ((28, 29, 30) if n % 2 == 0 else (30, 29, 28))]
    return middle + [None] + left + [None] + right       # None = a spare light behind the board, always dark

LAYOUTS = {     # w, h, light order, first hole across, first hole down, holes between lights
    "A": {"w": 25, "h": 15, "order": snake(25, 15), "ox": 3, "oy": 0, "step": 1},
    "B": {"w": 31, "h": 15, "order": full_board(), "ox": 0, "oy": 0, "step": 1},
    "C": {"w": 31, "h": 12, "order": snake(31, 12), "ox": 0, "oy": 1, "step": 1},
    "D": {"w": 16, "h": 8, "order": snake(16, 8), "ox": 0, "oy": 0, "step": 2},
}
W, H = 25, 15

def use(name):
    global LAYOUT, W, H
    LAYOUT, W, H = name, LAYOUTS[name]["w"], LAYOUTS[name]["h"]

# ---------- DRAWING ----------
OFF, WHITE, RED, GREEN, BLUE = (0, 0, 0), (255, 255, 255), (255, 0, 0), (0, 255, 0), (0, 96, 255)
GOLD, ORANGE, PINK, PURPLE, BROWN = (255, 176, 0), (255, 80, 0), (255, 32, 160), (128, 0, 255), (150, 55, 0)

FONT = {
    "0": "### #.# #.# #.# ###", "1": ".#. ##. .#. .#. ###", "2": "### ..# ### #.. ###", "3": "### ..# ### ..# ###", "4": "#.# #.# ### ..# ..#",
    "5": "### #.. ### ..# ###", "6": "### #.. ### #.# ###", "7": "### ..# ..# ..# ..#", "8": "### #.# ### #.# ###", "9": "### #.# ### ..# ###",
    "A": ".#. #.# ### #.# #.#", "B": "##. #.# ##. #.# ##.", "C": ".## #.. #.. #.. .##", "D": "##. #.# #.# #.# ##.", "E": "### #.. ##. #.. ###",
    "F": "### #.. ##. #.. #..", "G": ".## #.. #.# #.# .##", "H": "#.# #.# ### #.# #.#", "I": "### .#. .#. .#. ###", "J": "..# ..# ..# #.# .#.",
    "K": "#.# #.# ##. #.# #.#", "L": "#.. #.. #.. #.. ###", "M": "#...# ##.## #.#.# #...# #...#", "N": "#..# ##.# #.## #..# #..#", "O": "### #.# #.# #.# ###",
    "P": "### #.# ### #.. #..", "Q": "### #.# #.# ### ..#", "R": "##. #.# ##. #.# #.#", "S": ".## #.. .#. ..# ##.", "T": "### .#. .#. .#. .#.",
    "U": "#.# #.# #.# #.# ###", "V": "#.# #.# #.# #.# .#.", "W": "#...# #...# #.#.# ##.## #...#", "X": "#.# #.# .#. #.# #.#", "Y": "#.# #.# .#. .#. .#.",
    "Z": "### ..# .#. #.. ###", "!": "# # # . #", ".": ". . . . #", ":": ". # . # .", "-": ".. .. ## .. ..", " ": ".. .. .. .. ..",
}

def blank():
    return [[OFF] * W for _ in range(H)]

def dot(pic, x, y, color, part=1.0):
    """Light one spot. Overlapping glows keep the brighter one."""
    x, y = round(x), round(y)
    if 0 <= x < W and 0 <= y < H and part > 0:
        pic[y][x] = tuple(max(old, round(c * min(part, 1))) for old, c in zip(pic[y][x], color))

def box(pic, x, y, w, h, color, fill=True):
    for j in range(h):
        for i in range(w):
            if fill or i in (0, w - 1) or j in (0, h - 1):
                dot(pic, x + i, y + j, color)

def wide(words, sx=1):
    return sum(len(FONT[c].split()[0]) * sx + 1 for c in words) - 1

def text(pic, words, x, y, color, sx=1, sy=1):
    """sx and sy make the letters 2 lights wide or 2 lights tall."""
    for c in words:
        rows = FONT[c].split()
        for j, row in enumerate(rows):
            for i, on in enumerate(row):
                if on == "#":
                    for a in range(sx):
                        for b in range(sy):
                            dot(pic, x + i * sx + a, y + j * sy + b, color)
        x += len(rows[0]) * sx + 1

def line(pic, words, y, color, t, sx=1, sy=1):
    """Centered if it fits. If not, it has to scroll."""
    n = wide(words, sx)
    text(pic, words, (W - n) // 2 if n <= W else W - round(t / LOOP * (W + n)), y, color, sx, sy)

def ring(pic, cx, cy, size, color, part=1.0):
    for y in range(H):
        for x in range(W):
            dot(pic, x, y, color, (1 - abs(math.hypot(x - cx, y - cy) - size) / 0.8) * part)

def hue(n):
    return tuple(round(255 * c) for c in colorsys.hsv_to_rgb(n % 1, 1, 1))

def bounce(t, seconds, top):
    """Back and forth between 0 and top."""
    p = t / seconds % 1 * 2
    return top * (p if p <= 1 else 2 - p)

# ---------- THE ACTS: each one draws the picture for second t (0 to LOOP) ----------
def names(t):
    pic = blank()
    if H >= 12:
        gap = (H - 10) // 3
        line(pic, "NELLIE", gap, PINK, t)
        line(pic, "NASH", H - gap - 5, BLUE, t)
    else:
        first = t < LOOP / 2
        line(pic, "NELLIE" if first else "NASH", (H - 5) // 2, PINK if first else BLUE, t * 2 % LOOP)
    return pic

def score(t):
    pic, us, them = blank(), "21" if t < 5 else "24", "17"
    sx, sy = (2 if W >= 29 else 1), (2 if H >= 12 else 1)
    n, y = wide(us, sx), 1 if H > 12 else 0
    left = max(0, (W // 2 - n) // 2)
    blink = 5 <= t < 7 and int(t * 4) % 2
    text(pic, us, left, y, WHITE if blink else BLUE, sx, sy)
    text(pic, them, W - left - n, y, ORANGE, sx, sy)
    for x in range(round(W * (1 - t / LOOP))):                # game time running out along the bottom
        dot(pic, x, H - 1, RED if t > 7 else GREEN)
    return pic

def clock(t, now=None):
    pic, now = blank(), now or time.localtime()
    hour, mins = str(now.tm_hour % 12 or 12), "%02d" % now.tm_min
    if H < 12:                                                # tight fit: the first digit can only be a 1
        if len(hour) == 2:
            text(pic, "1", 0, 1, GREEN)
        text(pic, hour[-1], 4, 1, GREEN)
        text(pic, mins[0], 8, 1, GOLD)
        text(pic, mins[1], 12, 1, GOLD)
        if t % 1 < 0.5:
            dot(pic, 7, 2, WHITE)
            dot(pic, 7, 4, WHITE)
    else:
        sx = 2 if W >= 30 else 1
        words = hour + ":" + mins
        x, y = (W - wide(words, sx)) // 2, (H - 10) // 2
        text(pic, hour, x, y, GREEN, sx, 2)
        x += wide(hour, sx) + 1
        if t % 1 < 0.5:
            text(pic, ":", x, y, WHITE, sx, 2)
        text(pic, mins, x + sx + 1, y, GOLD, sx, 2)
    for x in range(round(W * now.tm_sec / 59)):
        dot(pic, x, H - 1, RED)
    return pic

def burst(pic, x, y, since, color=GOLD):
    if 0 <= since < 0.9:
        ring(pic, x, y, since * 9, color, 1 - since)

def targets(t):
    """A target slides around. Every 2.5 seconds somebody hits it."""
    pic = blank()
    r = 2 if H >= 12 else 1
    def spot(at):
        return r + bounce(at, 5, W - 1 - 2 * r), r + bounce(at + 1.2, 10 / 3, H - 1 - 2 * r)
    hit = t // 2.5 * 2.5
    if t - hit < 0.9 and t >= 2.5:
        burst(pic, *spot(hit), t - hit)
    else:
        x, y = map(round, spot(t))
        for j in range(-r, r + 1):
            for i in range(-r, r + 1):
                far = max(abs(i), abs(j))
                if not (r == 2 and abs(i) == abs(j) == 2):
                    dot(pic, x + i, y + j, WHITE if far == 0 else RED if far == r else (60, 60, 60))
    return pic

def cells():
    """Nine windows, 3 across and 3 down: (left, top, width, height)."""
    w, h = (W - 2) // 3, (H - 2) // 3
    ox, oy = (W - 3 * w - 2) // 2, (H - 3 * h - 2) // 2
    return [(ox + i * (w + 1), oy + j * (h + 1), w, h) for j in range(3) for i in range(3)]

def zones(t):
    """Throw the football through the green window. Windows you've made turn gold."""
    pic, order = blank(), [4, 0, 8, 2, 6, 1, 7]
    turn, part = int(t // 1.4), t % 1.4
    for n, (x, y, w, h) in enumerate(cells()):
        done = n in order[:turn]
        if done:
            box(pic, x, y, w, h, tuple(c // 2 for c in GOLD))
        elif turn < 7 and n == order[turn]:
            box(pic, x, y, w, h, WHITE if part > 1.2 else GREEN)
        else:
            box(pic, x, y, w, h, (0, 24, 64), fill=False)
    return pic

def tictac(t):
    """Two teams. Hit an open square to claim it."""
    pic, all_cells = blank(), cells()
    for a, b in ((0, 1), (1, 2)):
        x, y = all_cells[b][0] - 1, all_cells[b * 3][1] - 1
        for j in range(H):
            dot(pic, x, j, (70, 70, 70))
        for i in range(W):
            dot(pic, i, y, (70, 70, 70))
    moves = [4, 0, 2, 1, 6]                                   # blue wins on the diagonal 2, 4, 6
    for n, spot in enumerate(moves):
        if t < 1 + n * 1.2:
            break
        x, y, w, h = all_cells[spot]
        s = min(w, h, 4)
        x, y = x + (w - s) // 2, y + (h - s) // 2
        won = t > 6.2 and n % 2 == 0
        color = (WHITE if won and int(t * 4) % 2 else BLUE) if n % 2 == 0 else ORANGE
        for j in range(s):
            for i in range(s):
                on = s <= 2 or ((i == j or i + j == s - 1) if n % 2 == 0 else (i in (0, s - 1)) != (j in (0, s - 1)) or (s == 3 and (i, j) != (1, 1)))
                if on:
                    dot(pic, x + i, y + j, color)
    return pic

def pong(t):
    pic, tall = blank(), 4 if H >= 12 else 2
    x, y = 1 + bounce(t, 5, W - 3), bounce(t + 0.7, LOOP / 3, H - 1)
    for y0 in range(0, H, 2):
        dot(pic, W // 2, y0, (45, 45, 45))
    lag = bounce(t + 0.55, LOOP / 3, H - 1)
    for side, color in ((0, BLUE), (W - 1, ORANGE)):
        top = max(0, min(H - tall, round(lag) - tall // 2))
        box(pic, side, top, 1, tall, color)
    for n in (3, 2, 1):
        dot(pic, 1 + bounce(t - n * 0.07, 5, W - 3), bounce(t + 0.7 - n * 0.07, LOOP / 3, H - 1), WHITE, 0.35 / n)
    dot(pic, x, y, WHITE)
    return pic

def memory(t):
    """Watch the pattern, then hit it back in the same order. It gets one longer every time."""
    pic, order = blank(), [0, 3, 1, 2, 0]
    w, h = (W - 1) // 2, (H - 1) // 2
    n = int(t // 1.5)
    for k, color in enumerate((RED, GREEN, BLUE, GOLD)):
        lit = n < 5 and order[n] == k and t % 1.5 < 1
        if n >= 5:
            lit = int(t * 3) % 2 == 0                         # got it right
        box(pic, (W - w) * (k % 2), (H - h) * (k // 2), w, h, tuple(c if lit else c // 9 for c in color))
    return pic

def pads(t):
    """Reaction training: hit each pad before it fades."""
    pic, rnd = blank(), random.Random(7)
    s = 3 if H >= 12 else 2
    for n in range(12):
        x, y, color = rnd.randrange(W - s + 1), rnd.randrange(H - s - 1), rnd.choice((GREEN, BLUE, PINK))
        since = t - n * 0.8
        if 0 <= since < 0.8:
            box(pic, x, y, s, s, tuple(round(c * (1 - since * 0.8)) for c in color))
        burst(pic, x + s // 2, y + s // 2, since - 0.8, color)
    for x in range(round(W * t / LOOP)):
        dot(pic, x, H - 1, GOLD)
    return pic

def pictures(t):
    pic, which = blank(), int(t // 2.5)
    cx, cy, r = (W - 1) / 2, (H - 1) / 2, (H - 1) / 2
    for y in range(H):
        for x in range(W):
            u, v = (x - cx) / r, (y - cy) / r
            far = math.hypot(u, v)
            if which == 0 and far <= 1.04:                    # basketball
                seam = abs(u) < 0.5 / r or abs(v) < 0.5 / r or abs(math.hypot(abs(u) - 1.35, v) - 0.85) < 0.45 / r
                pic[y][x] = (25, 8, 0) if seam else ORANGE
            elif which == 1 and abs(v) <= 0.78 * (1 - (u / 1.5) ** 2):          # football
                lace = abs(v) < 0.5 / r and abs(u) < 0.6 or (abs(v) < 1.5 / r and abs(u) < 0.6 and round(x - cx) % 2 == 0)
                pic[y][x] = WHITE if lace or 1.02 < abs(u) < 1.02 + 1.1 / r else BROWN
            elif which == 2 and far <= 1.04:                  # volleyball
                a = math.atan2(v, u) + far * 0.9
                pic[y][x] = (WHITE, GOLD, BLUE)[int((a / math.tau + 1) * 6) % 3]
            elif which == 3:                                  # heart, beating
                k = 1.12 + 0.1 * math.sin(t * math.tau * 1.2)
                a, b = u * k * 1.15, -v * k * 1.12 + 0.12
                if (a * a + b * b - 0.72) ** 3 - a * a * b ** 3 * 1.6 <= 0:
                    pic[y][x] = RED
    return pic

def fireworks(t):
    pic, rnd = blank(), random.Random(4)
    for n in range(7):
        x, y, color = rnd.uniform(3, W - 4), rnd.uniform(1, H * 0.55), hue(rnd.random())
        since = t - n * 1.3
        if 0 <= since < 0.5:
            dot(pic, x, H - 1 - (H - 1 - y) * since / 0.5, WHITE, 0.6)
        elif 0.5 <= since < 1.9:
            age = since - 0.5
            for k in range(36):                               # three rings of sparks, falling as they fade
                a = k / 12 * math.tau + k // 12 * 0.26
                size = (1 - math.exp(-age * 3)) * H * (0.52, 0.36, 0.2)[k // 12]
                dot(pic, x + math.cos(a) * size, y + math.sin(a) * size * 0.9 + age * age * 1.5, color if k < 24 else WHITE, 1 - age / 1.4)
    return pic

def message(t):
    pic, words = blank(), "GO TEAM HOEGH!"
    s = 2 if H >= 12 else 1
    n = wide(words, s)
    text(pic, words, W - round(t / LOOP * (W + n)), (H - 5 * s) // 2, GOLD, s, s)
    return pic

def rainbow(t):
    return [[tuple(round(c * 0.6) for c in hue(x / W * 0.8 + y / H * 0.25 - t / LOOP * 2)) for x in range(W)] for y in range(H)]

STRAND_COLORS = [RED, GREEN, BLUE, GOLD, PINK]

def wires(t):
    """Each strand has its own color, and a white light walks the cord in order."""
    pic, order = blank(), LAYOUTS[LAYOUT]["order"]
    for n, cell in enumerate(order):
        if cell:
            pic[cell[1]][cell[0]] = tuple(c // 3 for c in STRAND_COLORS[n // PER_STRAND])
    at = int(t / LOOP * len(order))
    for n in range(max(0, at - 3), at + 1):
        if n < len(order) and order[n]:
            pic[order[n][1]][order[n][0]] = WHITE
    return pic

ACTS = {f.__name__: f for f in (targets, zones, tictac, pads, memory, pong, score, clock, names, message, pictures, fireworks, rainbow, wires)}

# ---------- TALKING TO THE LIGHTS ----------
MEMO = os.path.expanduser("~/.lights_address")
ADDRESS, PORT = "", 80
UDP = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
DDP_PORT = 4048
FAST = None                                                   # None = not sure yet, True = the lights hear the fast language
sent = 0

def ask(path, data=None, wait=3):
    body = None if data is None else json.dumps(data).encode()
    call = urllib.request.Request(f"http://{ADDRESS}:{PORT}{path}", data=body, headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(call, timeout=wait))

def is_wled(ip):
    try:
        info = json.load(urllib.request.urlopen(f"http://{ip}:{PORT}/json/info", timeout=3))
        return ip if "leds" in info and "ver" in info else None
    except Exception:
        return None

def find_lights():
    global ADDRESS
    while True:
        try:
            last = open(MEMO).read().strip()
        except OSError:
            last = ""
        found = is_wled(last) if last else None
        if not found:
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.connect(("8.8.8.8", 80))                    # sends nothing; just asks "what's my address?"
                near = s.getsockname()[0].rsplit(".", 1)[0] + "."
                print("Looking for the lights on this WiFi...")
                with ThreadPoolExecutor(50) as pool:
                    found = next((h for h in pool.map(is_wled, [near + str(n) for n in range(1, 255)]) if h), None)
            except OSError:
                pass
        if found:
            ADDRESS = found
            with open(MEMO, "w") as f:
                f.write(found)
            print("FOUND THE LIGHTS at " + found)
            return
        print("Not here yet. Are the lights plugged in and on the same WiFi as this Pi? Trying again in 5 seconds.")
        time.sleep(5)

def check_setup():
    """Say what WLED thinks it has, and what to fix."""
    leds = ask("/json/info")["leds"]
    count, need = leds.get("count", 0), min(STRANDS * PER_STRAND, len(LAYOUTS[LAYOUT]["order"]))
    print(f"WLED is set up for {count} lights. This arrangement uses {need}.")
    if count < need:
        print(f"  FIX: in WLED, open Config, LED Preferences, and set the length to {STRANDS * PER_STRAND}. Lights past {count} stay dark until then.")
    top = leds.get("maxpwr", 0)
    print(f"WLED's power limit is {top} mA." if top else "WLED's power limit is off.")
    return leds

def cable(pic):
    """Turn the picture into one long row of lights, in cord order."""
    row = [OFF] * (STRANDS * PER_STRAND)
    for n, cell in enumerate(LAYOUTS[LAYOUT]["order"][:len(row)]):
        if cell:
            row[n] = pic[cell[1]][cell[0]]
    return row

def send(row):
    global FAST, sent
    sent += 1
    if FAST is not False:
        data = bytes(c for light in row for c in light)
        UDP.sendto(struct.pack("!BBBBIH", 0x41, sent % 15 + 1, 0x0B, 1, 0, len(data)) + data, (ADDRESS, DDP_PORT))
        if FAST is None and sent % 15 == 0:
            FAST = True if ask("/json/info").get("live") else False if sent >= 45 else None
            if FAST is not None:
                print("Fast pictures: " + ("yes" if FAST else "no, using the regular way"))
        return
    for start in range(0, len(row), 200):                     # the regular way: small bites, or the controller chokes
        spots = [start] + ["%02X%02X%02X" % light for light in row[start:start + 200]]
        ask("/json/state", {"on": True, "transition": 0, "seg": {"id": 0, "fx": 0, "i": spots}})

def set_brightness():
    ask("/json/state", {"on": True, "bri": min(BRIGHT, BRIGHT_TOP), "transition": 0})

# ---------- THE REMOTE: the web page can pick an act and an arrangement ----------
REMOTE = "https://xfnxjkstiwnrshprnzsz.supabase.co/rest/v1/quiz_answers?id=eq.wd%7Cremote&select=note"
KEY = "sb_publishable_cFFIRMpngL0aFzQ7SHe2eg_lpK7k9Jg"
WANT = {"act": "auto", "layout": None, "seen": 0}

def listen():
    while True:
        try:
            rows = json.load(urllib.request.urlopen(urllib.request.Request(REMOTE, headers={"apikey": KEY, "Authorization": "Bearer " + KEY}), timeout=5))
            note = json.loads(rows[0]["note"]) if rows else {}
            if note.get("t", 0) > WANT["seen"]:
                old = time.time() - note["t"] / 1000 > 6 * 3600                # forget presses from hours ago
                WANT["seen"] = note["t"]
                if not old and note.get("act") in list(ACTS) + ["auto"] and note.get("layout") in LAYOUTS:
                    WANT.update(act=note["act"], layout=note["layout"])
        except Exception:
            pass                                              # no internet? Keep playing.
        time.sleep(1)

def run():
    began, misses = time.time(), 0
    while True:
        if WANT["layout"] and WANT["layout"] != LAYOUT:
            use(WANT["layout"])
        t = time.time() - began
        act = AUTO[int(t // LOOP) % len(AUTO)] if WANT["act"] == "auto" else WANT["act"]
        try:
            send(cable(ACTS[act](t % LOOP)))
            misses = 0
        except Exception as e:
            misses += 1
            if misses >= 5:
                print("Lost the lights:", e)
                find_lights()
                set_brightness()
                misses = 0
        time.sleep(0.04)

def watt_test():
    global STRANDS
    STRANDS = 1
    leds = check_setup()
    set_brightness()
    print(f"Strand 1 is all white at brightness {min(BRIGHT, BRIGHT_TOP)} of 255. Read the watt meter. Ctrl+C stops it.")
    n = 0
    while True:
        send([WHITE] * PER_STRAND)
        n += 1
        if n % 100 == 0:
            leds = ask("/json/info")["leds"]
            top, guess = leds.get("maxpwr", 0), leds.get("pwr", 0)
            if top and guess >= top * 0.95:
                print(f"CAREFUL: WLED is holding the lights back at its {top} mA limit, so the meter reads LOW.")
        time.sleep(0.05)

if __name__ == "__main__":
    words = sys.argv[1:]
    if "--strands" in words:
        STRANDS = max(1, min(5, int(words[words.index("--strands") + 1])))
    if "--bright" in words:
        BRIGHT = int(words[words.index("--bright") + 1])
    if "--layout" in words:
        LAYOUT = words[words.index("--layout") + 1].upper()
    if "--act" in words:
        WANT["act"] = words[words.index("--act") + 1]
    use(LAYOUT)
    find_lights()
    try:
        if "--watts" in words:
            watt_test()
        check_setup()
        set_brightness()
        threading.Thread(target=listen, daemon=True).start()
        print("The wall is on. Ctrl+C stops it.")
        run()
    except KeyboardInterrupt:
        print("Stopped.")
