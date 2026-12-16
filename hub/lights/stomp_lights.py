# Pi Light Lab - Part 3: stomp on the pressure pad, the roof lights up
# Wiring: mat wire 1 -> GPIO17 (pin 11), mat wire 2 -> GND (pin 9)

import random
import time
import requests
from gpiozero import Button

LIGHTS = "http://192.168.40.79"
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
