# Writes hub/wall/ideas/ideas.json from hub/wall/ideas.py. Run after changing it:  python tools/wall_ideas.py
import json, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hub", "wall")
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True
import ideas
FPS = 10
CHARS = "".join(chr(c) for c in range(35, 127) if chr(c) not in '\\"')
out = {"w": ideas.W, "h": ideas.H, "fps": FPS, "acts": {}}
for name, f in ideas.IDEAS.items():
    frames = [[c for row in f(n / FPS) for c in row] for n in range(ideas.LOOP * FPS)]
    assert all(len(fr) == ideas.W * ideas.H for fr in frames), name
    for bits in (17, 34, 51, 85):                           # coarser colors until each fits in one character
        near = [[tuple(max(0, min(255, round(v / bits) * bits)) for v in c) for c in fr] for fr in frames]
        colors = sorted({c for fr in near for c in fr})
        if len(colors) <= len(CHARS):
            break
    key = {c: CHARS[i] for i, c in enumerate(colors)}
    out["acts"][name] = {"colors": ["%02x%02x%02x" % c for c in colors], "frames": ["".join(key[c] for c in fr) for fr in near]}
    print(name, bits, len(colors))
os.makedirs(os.path.join(ROOT, "ideas"), exist_ok=True)
with open(os.path.join(ROOT, "ideas", "ideas.json"), "w", newline="\n") as fh:
    json.dump(out, fh, separators=(",", ":"))
