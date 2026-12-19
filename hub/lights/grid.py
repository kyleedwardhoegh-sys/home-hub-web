# Light Quest - Chapter 3: the MINI GAME BOY
# Lay the lights in a zigzag grid on the floor, then this program turns them into a screen.
# Nash + Dad. Run in Thonny. Edit the pictures at the bottom!

import time
import requests

LIGHTS = "http://192.168.40.79"
WIDTH = 5          # pods across each row   (change if your grid is bigger)
HEIGHT = 5         # number of rows
ZIGZAG = True      # True = row 2 goes back right-to-left (the cable snakes back and forth)
MIRROR = True      # True = flip left <-> right (Nash + Dad 2026-12-19: the picture was backwards)
FLIP = False       # True = flip top <-> bottom (if pictures show upside-down)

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

# Say any of these names in option 8, or type a hex code like 3000FF
NAMED = {"black light": "3000FF", "blacklight": "3000FF", "red": "FF0000", "green": "00FF00", "blue": "0040FF",
         "yellow": "FFD000", "purple": "6E00C8", "gold": "FFAA00", "white": "FFFFFF", "pink": "FF4FA3",
         "cyan": "00E5FF", "ice": "00E5FF", "magenta": "FF00C8", "teal": "00C896", "orange": "FF5000",
         "lime": "80FF00", "slime": "80FF00", "warm white": "FFB070", "candle": "FFB070"}

def send(state):
    try:
        requests.post(LIGHTS + "/json/state", json=state, timeout=3)
    except requests.exceptions.RequestException:
        print("💡 Can't reach the light controller at " + LIGHTS + ".")
        print("   Is it plugged in? Unplug it for 10 seconds, plug back in, wait 30 seconds, try again.")

def pod_number(x, y):
    """Which pod on the cable is at column x, row y? (0,0) = top-left of the picture."""
    if MIRROR:
        x = WIDTH - 1 - x
    if FLIP:
        y = HEIGHT - 1 - y
    if ZIGZAG and y % 2 == 1:
        return y * WIDTH + (WIDTH - 1 - x)     # odd rows run backwards
    return y * WIDTH + x

def show(picture):
    """picture = list of strings, one per row, one letter per pod."""
    data = []
    for y in range(HEIGHT):
        row = picture[y] if y < len(picture) else ""
        for x in range(WIDTH):
            letter = row[x] if x < len(row) else "."
            data += [pod_number(x, y), COLORS.get(letter, "000000")]
    send({"on": True, "bri": 160, "seg": {"fx": 0, "i": data}})

def clear():
    send({"on": True, "seg": [{"frz": False, "fx": 0, "col": [[0, 0, 0]]}]})

def fill(hexcolor, bri=160):
    """Every pod in the grid one color."""
    data = []
    for y in range(HEIGHT):
        for x in range(WIDTH):
            data += [pod_number(x, y), hexcolor]
    send({"on": True, "bri": bri, "seg": {"fx": 0, "i": data}})

def black_light():
    """Black-light party: deep violet that slowly breathes, with neon sparkles."""
    import random
    neon = ["00E5FF", "FF00C8", "80FF00"]
    for step in range(60):
        data = []
        for y in range(HEIGHT):
            for x in range(WIDTH):
                c = random.choice(neon) if random.random() < 0.08 else "3000FF"
                data += [pod_number(x, y), c]
        bri = 60 + int(100 * abs(((step % 20) - 10) / 10))
        send({"on": True, "bri": bri, "seg": {"fx": 0, "i": data}})
        time.sleep(0.15)
    fill("3000FF", 90)

def test_order():
    """Light the pods one at a time, in grid order. If the dot jumps around, fix WIDTH or ZIGZAG."""
    for y in range(HEIGHT):
        for x in range(WIDTH):
            pic = ["." * WIDTH for _ in range(HEIGHT)]
            pic[y] = pic[y][:x] + "G" + pic[y][x + 1:]
            show(pic)
            time.sleep(0.25)

def snake(laps=2):
    """A little snake that slithers back and forth across every row."""
    path = []
    for y in range(HEIGHT):
        xs = range(WIDTH) if y % 2 == 0 else range(WIDTH - 1, -1, -1)
        path += [(x, y) for x in xs]
    body = []
    for _ in range(laps):
        for spot in path:
            body = (body + [spot])[-4:]                     # snake length 4 (change it!)
            pic = [["." for _ in range(WIDTH)] for _ in range(HEIGHT)]
            for i, (bx, by) in enumerate(body):
                pic[by][bx] = "Y" if i == len(body) - 1 else "G"   # yellow head, green body
            show(["".join(r) for r in pic])
            time.sleep(0.2)

# ---------- PICTURES (Nash: draw your own! one letter per pod) ----------
SMILE = [
    ".Y.Y.",
    ".Y.Y.",
    ".....",
    "Y...Y",
    ".YYY.",
]
VIKINGS = [
    "PPPPP",
    "P.O.P",
    "POOOP",
    "P.O.P",
    "PPPPP",
]
NASH = [            # Nash: change this one!
    "B...B",
    ".B.B.",
    "..B..",
    ".B.B.",
    "B...B",
]

# ---------- NASH'S OWN FILE: my_pictures.py (Claude's updates NEVER touch it) ----------
# Put your pictures and colors in ~/lights/my_pictures.py. Anything there replaces the same name here.
import os
MINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "my_pictures.py")
if not os.path.exists(MINE):
    with open(MINE, "w") as f:
        f.write('''# Nash's pictures. Claude's code updates never change this file.
# One letter per pod: . off, R red, G green, B blue, Y yellow, P purple, O gold, W white,
# K pink, V black light, C cyan, M magenta, T teal, N orange, L lime, A candle

NASH = [
    "B...B",
    ".B.B.",
    "..B..",
    ".B.B.",
    "B...B",
]
''')
mine = {}
exec(open(MINE).read(), mine)
NASH = mine.get("NASH", NASH)
SMILE = mine.get("SMILE", SMILE)
VIKINGS = mine.get("VIKINGS", VIKINGS)
COLORS.update(mine.get("COLORS", {}))

clear()            # start with every pod off, so only the grid lights up
while True:
    print("\n1 Test the grid order   2 Smiley   3 Vikings   4 Nash's picture   5 Snake   6 Clear")
    print("7 Black light party    8 Any color (type a name or hex)   q Quit")
    c = input("> ").strip().lower()
    if c == "1": test_order()
    elif c == "2": show(SMILE)
    elif c == "3": show(VIKINGS)
    elif c == "4": show(NASH)
    elif c == "5": snake()
    elif c == "6": clear()
    elif c == "7": black_light()
    elif c == "8":
        name = input("Color name or hex (e.g. black light, cyan, 3000FF): ").strip().lower()
        fill(NAMED.get(name, name.lstrip("#").upper()))
    elif c == "q": break
