# Light Quest: grab Claude's latest Code Drop, save it, and run it.
# On the Pi terminal:  curl -s https://home-hub-web-hoegh-home.vercel.app/hub/lights/getcode.py | python3
import json, os, subprocess, sys, urllib.request

SB = "https://xfnxjkstiwnrshprnzsz.supabase.co/rest/v1"
KEY = "sb_publishable_cFFIRMpngL0aFzQ7SHe2eg_lpK7k9Jg"
req = urllib.request.Request(SB + "/quiz_answers?id=eq.lq%7Ccode&select=note",
                             headers={"apikey": KEY, "Authorization": "Bearer " + KEY})
note = json.loads(json.load(urllib.request.urlopen(req, timeout=15))[0]["note"])
folder = os.path.expanduser("~/lights")
os.makedirs(folder, exist_ok=True)
path = os.path.join(folder, note["name"])
# never lose Nash's edits: if the file on the Pi is different, keep a dated copy first
if os.path.exists(path) and open(path).read() != note["code"]:
    import time
    keep = os.path.join(folder, note["name"].replace(".py", "") + "-mine-" + time.strftime("%m%d-%H%M") + ".py")
    os.rename(path, keep)
    print("Your edited version was kept as", keep)
with open(path, "w") as f:
    f.write(note["code"])
print("Saved", path, "-", note.get("note", ""))
print("Running it now (Ctrl+C to stop)...\n")
# stdin is the download pipe, so give the program the real keyboard (menus with input() need it)
try:
    kb = open("/dev/tty")
except OSError:
    kb = None
sys.exit(subprocess.call([sys.executable, path], cwd=folder, stdin=kb))
