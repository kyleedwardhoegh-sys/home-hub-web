# Light Quest AUTO MODE: leave this running on the Pi. Whenever Claude sends new code
# (the Code Drop), it saves it to ~/lights/ and restarts it by itself. No copy/paste.
# Start it once in Terminal:   wget -qO- home-hub-web-hoegh-home.vercel.app/auto.py | python3
# Stop: Ctrl+C.
import json, os, subprocess, sys, time, urllib.request

SB = "https://xfnxjkstiwnrshprnzsz.supabase.co/rest/v1"
KEY = "sb_publishable_cFFIRMpngL0aFzQ7SHe2eg_lpK7k9Jg"
FOLDER = os.path.expanduser("~/lights")
os.makedirs(FOLDER, exist_ok=True)


def latest():
    req = urllib.request.Request(SB + "/quiz_answers?id=eq.lq%7Ccode&select=note",
                                 headers={"apikey": KEY, "Authorization": "Bearer " + KEY})
    return json.loads(json.load(urllib.request.urlopen(req, timeout=10))[0]["note"])


def save(note):
    path = os.path.join(FOLDER, note["name"])
    if os.path.exists(path) and open(path).read() != note["code"]:
        keep = os.path.join(FOLDER, note["name"].replace(".py", "") + "-mine-" + time.strftime("%m%d-%H%M") + ".py")
        os.rename(path, keep)
        print("  (your edited version was kept as", keep + ")")
    with open(path, "w") as f:
        f.write(note["code"])
    return path


try:
    keyboard = open("/dev/tty")
except OSError:
    keyboard = None

print("🤖 AUTO MODE on. Claude's new code will appear and start by itself. Ctrl+C to stop.\n")
seen, child = None, None
while True:
    try:
        note = latest()
        if note.get("at") != seen:
            seen = note.get("at")
            if child and child.poll() is None:
                child.terminate()
                try:
                    child.wait(3)
                except subprocess.TimeoutExpired:
                    child.kill()
                print("\n⏹  stopped the old program")
            path = save(note)
            print(f"\n⬇  NEW from Claude: {note['name']}  {note.get('note', '')}\n▶  running it…\n")
            child = subprocess.Popen([sys.executable, path], cwd=FOLDER, stdin=keyboard)
    except KeyboardInterrupt:
        break
    except Exception as e:  # Wi-Fi hiccup: just try again
        pass
    try:
        time.sleep(3)
    except KeyboardInterrupt:
        break
if child and child.poll() is None:
    child.terminate()
print("\n👋 AUTO MODE off.")
