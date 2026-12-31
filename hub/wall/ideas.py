# IDEAS FOR THE BIG WALL (25 x 15): scripted previews of games and scenes that don't exist yet.
# See them: https://home-hub-web-hoegh-home.vercel.app/hub/wall/ideas/   Rebuild that page's pictures: python tools/wall_ideas.py
# Each one draws the picture for second t (0 to LOOP), using the drawing tools in big.py.
import math
import random

import big
from big import BLUE, BROWN, GOLD, GREEN, OFF, ORANGE, PINK, PURPLE, RED, WHITE, blank, box, burst, dot, line, text, wide

LOOP = 12
W, H = 25, 15
CYAN, SAND, LEAF = (0, 200, 255), (200, 130, 40), (0, 150, 30)
big.use("A")

def dim(color, part):
    return tuple(round(c * max(0, min(1, part))) for c in color)

def put(pic, x, y, color):
    """Like dot, but covers what was there."""
    x, y = round(x), round(y)
    if 0 <= x < W and 0 <= y < H:
        pic[y][x] = color

def beach(t):
    """Sunset, water and a palm tree."""
    pic = blank()
    for y in range(H):
        for x in range(W):
            if y < 9:
                pic[y][x] = (90 + y * 18, 10 + y * 7, max(0, 90 - y * 10))
            elif y < 12:
                pic[y][x] = (0, 60, 150) if math.sin(x * 0.9 + y * 2 + t * 3) < 0.6 else (90, 190, 255)
            else:
                pic[y][x] = SAND
            if y < 9 and math.hypot(x - 17, y - 7) < 3.3:
                pic[y][x] = GOLD
    for y in range(4, 13):
        put(pic, 5 + (y < 8) + (y < 6), y, BROWN)
    sway = round(math.sin(t * 1.5) * 0.6)
    for x, y in ((7, 3), (6, 2), (5, 2), (4, 3), (3, 4), (8, 2), (9, 2), (10, 3), (11, 4), (6, 4), (5, 5), (8, 4), (9, 5), (7, 1), (6, 3), (8, 3)):
        put(pic, x + (sway if y > 3 else 0), y, LEAF)
    return pic

def fill(t):
    order = [(x, y) for y in range(H) for x in range(W)]
    random.Random(5).shuffle(order)
    pic, scene = blank(), beach(t)
    lit = min(len(order), int(len(order) * (t / 7) ** 1.3))
    turned = int(len(order) * max(0, t - 7.6) / 1.2)
    for n, (x, y) in enumerate(order[:lit]):
        pic[y][x] = scene[y][x] if n < turned else dim((PINK, BLUE, PURPLE, GREEN)[n % 4], 1 if n > lit - 6 else 0.6)
    return pic

def eyesup(t):
    """The bright side says which hand. Add up the numbers."""
    pic, nums = blank(), ((7, 3, GREEN), (4, 15, GOLD), (9, 9, CYAN))
    if t < 9:
        n, part = int(t // 3), t % 3
        number, x, color = nums[n]
        box(pic, 0 if n % 2 == 0 else W - 2, 0, 2, H, dim(WHITE, 0.35 + 0.35 * (int(t * 3) % 2)))
        if 0.3 < part < 2.2:
            text(pic, str(number), x, 3, color, 2, 2)
    else:
        text(pic, "20", 6, 3, WHITE if int(t * 4) % 2 and t < 10.5 else GREEN, 2, 2)
    return pic

def buzzer(t):
    pic = blank()
    if t < 5:
        left = 1 - t / 5
        color = RED if t >= 3 else GOLD
        edge = [(x, 0) for x in range(W)] + [(W - 1, y) for y in range(1, H)] + [(x, H - 1) for x in range(W - 2, -1, -1)] + [(0, y) for y in range(H - 2, 0, -1)]
        for x, y in edge[:round(len(edge) * left)]:
            put(pic, x, y, color)
        text(pic, str(5 - int(t)), 11 - 1, 3, dim(WHITE, 1.2 - (t % 1) * 0.6), 2, 2)
    elif t < 8:
        box(pic, 22, 1, 2, 6, WHITE)
        box(pic, 16, 6, 6, 1, RED)
        for y in range(7, 11):
            for x in range(16 + (y > 8), 22 - (y > 8)):
                if (x + y) % 2:
                    put(pic, x, y, (90, 90, 90))
        p = (t - 5) / 1.6
        x, y = (2 + 16.5 * p, 13 - 34 * p + 27 * p * p) if p < 1 else (18.5, 6 + (p - 1) * 14)
        for a in range(-1, 2):
            for b in range(-1, 2):
                if abs(a) + abs(b) < 2:
                    put(pic, x + a, y + b, ORANGE)
    else:
        for n, (x, y) in enumerate(((4, 3), (20, 3), (4, 12), (20, 12), (12, 2))):
            burst(pic, x, y, (t - 8 - n * 0.6) , (GOLD, PINK, BLUE, GREEN, WHITE)[n])
        line(pic, "WIN!", 5, WHITE if int(t * 4) % 2 else GOLD, t)
    return pic

def defense(t):
    """Three receivers. The first one open gets covered late; the second read is the throw."""
    pic, play, s = blank(), int(t // 4), t % 4
    bait, open_ = ((0, 2), (2, 1), (1, 0))[play]
    for x in range(0, W, 2):
        for y in (4, 9):
            put(pic, x, y, (20, 40, 20))
    at = []
    for n in range(3):
        x = 3 + 9 * n + (math.sin(s * 1.6 + n + play) * 1.5)
        at.append((round(x), round(10 - min(s, 2.6) * 2.8)))
    for n, (x, y) in enumerate(at):
        free = (n == bait and 0.8 < s < 1.7) or (n == open_ and s >= 1.7)
        if s > 3.1 and n == open_:
            burst(pic, x, y, s - 3.1, GREEN)
            continue
        box(pic, x - 1, y - 1, 3, 3, GREEN if free else (0, 40, 110))
        gap = 5 if free else 2
        put(pic, x + (gap if n < 2 else -gap), y, RED)
        put(pic, x + (gap if n < 2 else -gap), y + 1, RED)
    p = (s - 2.4) / 0.7
    if p <= 1:
        x, y = at[open_]
        for back in (0.16, 0.08, 0):
            q = max(0, p - back)
            put(pic, 12 + (x - 12) * q, 14 + (y - 14) * q, dim((255, 150, 60), 1 - back * 4))
    return pic

FISH = ("..###...#", ".#######.", "########.", ".#######.", "..###...#")

def bite(t):
    pic = blank()
    for x, y in ((3, 1), (9, 0), (15, 2), (6, 3)):
        put(pic, x, y, (70, 70, 90))
    for x, y in ((21, 0), (22, 0), (20, 1), (21, 1), (22, 1), (23, 1), (21, 2), (22, 2)):
        if t < 9.2:                                       # the moon makes room for the size
            put(pic, x, y, (230, 220, 170))
    for y in range(6, H):
        for x in range(W):
            pic[y][x] = (0, 50 - y * 2, 110 - y * 4) if y > 6 or math.sin(x * 0.8 + t * 2) < 0.3 else (40, 120, 200)
    if t < 8:
        for start, y, way in ((0, 9, 1), (20, 12, -1)):
            x0 = (start + way * t * 2.2) % 34 - 5
            for i in range(5):
                put(pic, x0 + i, y, (0, 85, 95))
        down = 0 if t < 5.5 else 2 + (int(t * 5) % 2)
        y = 5 + down + (round(math.sin(t * 2) * 0.5) if t < 5.5 else 0)
        for j in range(0, y - 1):
            put(pic, 12, j, (60, 60, 60))
        put(pic, 12, y - 1, WHITE)
        put(pic, 12, y, RED)
        put(pic, 12, y + 1, RED)
        if t >= 5.5 and int(t * 4) % 2:
            text(pic, "!", 16, 0, GOLD)
            text(pic, "!", 8, 0, GOLD)
    else:
        top = round(max(6, 14 - (t - 8) * 8))
        for j, row in enumerate(FISH):
            for i, on in enumerate(row):
                if on == "#":
                    put(pic, 8 + i, top + j + 2, OFF if (i, j) == (2, 1) else (90, 220, 90) if j < 2 else (220, 200, 90))
        if t > 9.2:
            line(pic, "24 IN", 0, GOLD, t)
    return pic

CODE = (GREEN, PINK, BLUE, GOLD)
TRIES = ((RED, RED, BLUE, BLUE), (PINK, GREEN, BLUE, RED), (GREEN, GOLD, BLUE, PINK), CODE)

def crack(t):
    pic = blank()
    for n, guess in enumerate(TRIES):
        since, y = t - 0.5 - n * 2.4, 1 + n * 3
        if since < 0:
            break
        win = guess == CODE and since > 1.4
        for i, color in enumerate(guess):
            if since > i * 0.2:
                box(pic, 1 + i * 4, y, 3, 2, dim(color, 1 if not win or int(t * 4) % 2 else 0.4))
        spot = sum(a == b for a, b in zip(guess, CODE))
        near = sum(min(guess.count(c), CODE.count(c)) for c in set(guess)) - spot
        if since > 1.2:
            for i in range(spot + near):
                put(pic, 18 + i, y, WHITE if i < spot else (255, 60, 0))
    for x in range(W):
        put(pic, x, 13, (40, 40, 40))
    return pic

def squish(t):
    pic = blank()
    blobs = []
    for n, color in enumerate((PINK, (150, 40, 255), (0, 200, 170))):
        a = t / LOOP * math.tau
        x, y = 12 + math.sin(a + n * 2.1) * 7, 7 + math.cos(a * 2 + n * 2.1) * 2.5
        since = t - (1.5 + n * 3.6)
        squash = 0.55 * math.exp(-since * 1.3) * math.cos(since * 8) if since >= 0 else 0
        blobs.append((x, y, 1 + squash, 1 - squash, color, since))
    for y in range(H):
        for x in range(W):
            pull = [9 / (((x - bx) / sx) ** 2 + ((y - by) / sy) ** 2 + 0.6) for bx, by, sx, sy, _, _ in blobs]
            total = sum(pull)
            part = min(1, max(0, (total - 0.55) / 0.5))
            if part:
                pic[y][x] = tuple(round(min(255, sum(p * b[4][k] for p, b in zip(pull, blobs)) / total) * part) for k in range(3))
    for bx, by, _, _, _, since in blobs:
        if 0 <= since < 0.25:
            box(pic, round(bx) - 1, round(by) - 1, 3, 3, WHITE)
    return pic

def flag(name, x, y):
    if name == "JAPAN":
        return (220, 0, 30) if math.hypot(x - 12, y - 7) < 4.6 else (200, 200, 200)
    if name == "BRAZIL":
        if math.hypot(x - 12, y - 7) < 3.4:
            return WHITE if abs(y - 6.4 - (x - 12) * 0.25) < 0.5 else (0, 30, 180)
        return (255, 200, 0) if abs(x - 12) / 11.5 + abs(y - 7) / 6.8 <= 1 else (0, 140, 40)
    return (0, 40, 190) if x < 8 else (200, 200, 200) if x < 17 else (220, 0, 20)

def flags(t):
    pic, n, s = blank(), int(t // 4), t % 4
    name = ("JAPAN", "BRAZIL", "FRANCE")[n]
    tiles = [(i, j) for i in range(5) for j in range(3)]
    random.Random(n + 3).shuffle(tiles)
    if s < 3:
        for i, j in tiles[:int(s / 2 * 15) + 1]:
            for x in range(i * 5, i * 5 + 5):
                for y in range(j * 5, j * 5 + 5):
                    pic[y][x] = flag(name, x, y)
    else:
        line(pic, name, 5, GOLD, t)
    return pic

def campfire(t):
    pic, a = blank(), t / LOOP * math.tau
    for x in range(W):
        reach = 1 - abs(x - 12) / 8.5
        if reach <= 0:
            continue
        lick = 0.75 + 0.16 * math.sin(a * 9 + x * 1.3) + 0.13 * math.sin(a * 14 - x * 2.1)
        tall = 10.5 * reach ** 0.7 * lick
        for y in range(H - 2):
            up = H - 2 - y
            if up <= tall:
                hot = 1 - up / (tall + 0.5)
                pic[y][x] = (255, round(40 + 170 * hot), round(60 * hot * hot)) if hot > 0.2 else (190, 25, 0)
    for x in range(5, 20):
        put(pic, x, 13, BROWN if x % 4 else (90, 30, 0))
        put(pic, x + (1 if x < 12 else -1), 14, (90, 30, 0) if x % 3 else BROWN)
    for n, (x, y) in enumerate(((2, 2), (22, 3), (5, 0), (19, 0), (1, 6), (23, 7), (8, 1), (16, 2))):
        if t > 1 + n * 1.2:
            put(pic, x, y, dim(WHITE, 0.65 + 0.35 * math.sin(t * 4 + n)))
    return pic

HEART = (".###.###.", "#########", "####X####", "###XXX###", "####X####", ".###X###.", "..##X##..", "...###...", "....#....")

def rose(t):
    pic, cx, cy = blank(), 12, 7
    stage = lambda n: min(1, max(0, (t - n * 2) / 0.8))
    for y in range(H):
        for x in range(W):
            r, a = math.hypot(x - cx, y - cy), math.atan2(y - cy, x - cx) + math.pi / 2
            petal = 4.9 + 1.2 * abs(math.cos(2.5 * a))
            if 6.5 <= r < 7.6:
                pic[y][x] = dim(GOLD, stage(3))
            elif r < 6.5 and r > petal:
                pic[y][x] = dim((0, 70, 255), stage(2))
            elif r <= petal:
                pic[y][x] = dim((190, 190, 190), stage(1))
    for j, row in enumerate(HEART):
        for i, on in enumerate(row):
            if on != ".":
                put(pic, cx - 4 + i, cy - 4 + j, OFF if on == "X" else dim(RED, 0.2 + 0.8 * stage(0)))
    return pic

def grandpa(t):
    """Hours green, minutes yellow, seconds red. Count 1, 2, 4, 8 from the bottom of each column."""
    pic, digits = blank(), "0456%02d" % (18 + int(t))
    for n, (digit, tall) in enumerate(zip(digits, (1, 4, 3, 4, 3, 4))):
        color = (GREEN, GOLD, RED)[n // 2]
        for bit in range(tall):
            box(pic, n * 4 + n // 2, 12 - bit * 4, 2, 2, color if int(digit) >> bit & 1 else dim(color, 0.09))
    return pic

def postcard(t):
    scene = beach(t)
    if t < 7:                                             # it draws itself, like a finger on a phone
        n = int(W * H * t / 4)
        return [[scene[y][x] if y * W + (x if y % 2 == 0 else W - 1 - x) < n else OFF for x in range(W)] for y in range(H)]
    pic = blank()
    line(pic, "HI MN!", 5, CYAN if int(t * 2) % 2 else PINK, t)
    for x in range(W):
        put(pic, x, 13 + round(0.5 + 0.5 * math.sin(x * 0.8 + t * 4)), BLUE)
    return pic

IDEAS = {f.__name__: f for f in (fill, eyesup, buzzer, defense, bite, crack, squish, flags, campfire, rose, grandpa, postcard)}
