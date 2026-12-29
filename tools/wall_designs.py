# Writes hub/wall/designs/A.json ... D.json from hub/wall/big.py, so the web page shows exactly what the wall will play.
# Run after changing big.py:  python tools/wall_designs.py
import json, os, sys, time
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hub", "wall")
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True
import big
FPS = 10
CHARS = "".join(chr(c) for c in range(35, 127) if chr(c) not in '\\"')
for name, lay in big.LAYOUTS.items():
    big.use(name)
    out = {k: lay[k] for k in ("w", "h", "ox", "oy", "step", "order")} | {"fps": FPS, "acts": {}}
    for act, f in big.ACTS.items():
        frames = []
        for n in range(big.LOOP * FPS):
            t = n / FPS
            pic = f(t, time.struct_time((2026, 12, 29, 12, 45, 20 + int(t), 1, 363, 0))) if act == "clock" else f(t)
            assert len(pic) == lay["h"] and all(len(r) == lay["w"] for r in pic), (name, act)
            frames.append([c for r in pic for c in r])
        for bits in (17, 34, 51, 85):                       # coarser colors until they fit in one character each
            near = [[tuple(min(255, round(v / bits) * bits) for v in c) for c in fr] for fr in frames]
            colors = sorted({c for fr in near for c in fr})
            if len(colors) <= len(CHARS):
                break
        key = {c: CHARS[i] for i, c in enumerate(colors)}
        out["acts"][act] = {"colors": ["%02x%02x%02x" % c for c in colors], "frames": ["".join(key[c] for c in fr) for fr in near]}
    path = os.path.join(ROOT, "designs", name + ".json")
    with open(path, "w", newline="\n") as fh:
        json.dump(out, fh, separators=(",", ":"))
    print(name, os.path.getsize(path) // 1024, "KB", {a: len(v["colors"]) for a, v in out["acts"].items()})
