"""Screenshots for the timer tutorial (hub/tour/timer.html, Kyle 2026-11-29).
Real hub at 720x1280, Supabase writes blocked. Run from the repo root:  python -I -X utf8 tools/timer_shots.py"""
import asyncio, json, pathlib, subprocess, sys, time
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "hub" / "tour" / "img"
W, H = 720, 1280

async def main():
    srv = subprocess.Popen([sys.executable, "-m", "http.server", "8822"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    spots = {}
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(channel="msedge")
            ctx = await b.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
            pg = await ctx.new_page()
            async def guard(route):
                if route.request.method not in ("GET", "HEAD", "OPTIONS"): return await route.abort()
                await route.continue_()
            await pg.route(lambda u: "supabase.co" in u, guard)
            await pg.add_init_script("localStorage.removeItem('hub.timer.v1')")
            await pg.goto("http://localhost:8822/hub/?app=stars&kiosk=1", wait_until="networkidle")
            await pg.wait_for_timeout(2500)
            async def shot(name, *sels):
                rings = []
                for s in sels:
                    bb = await pg.locator(s).first.bounding_box()
                    if bb: rings.append([round((bb["x"] + bb["width"] / 2) / W * 100, 1), round((bb["y"] + bb["height"] / 2) / H * 100, 1), round(max(bb["width"], bb["height"]) / W * 100 + 4, 1)])
                await pg.screenshot(path=str(OUT / f"{name}.jpg"), type="jpeg", quality=74)
                spots[name] = rings; print(name, rings)
            await shot("timer-tab", "#tm-tab")
            await pg.click("#tm-tab"); await pg.wait_for_timeout(300)
            await pg.click('[data-a="wgo"]'); await pg.wait_for_timeout(2300)
            await shot("timer-watch", '[data-a="lap"]', '[data-a="wstop"]')
            await pg.click('[data-a="wstop"]'); await pg.click('[data-a="wreset"]')
            await pg.click('[data-tab="timer"]'); await pg.wait_for_timeout(200)
            await pg.click('[data-len="60"]'); await pg.wait_for_timeout(200)
            await shot("timer-count", '[data-len="60"]', '[data-a="tgo"]')
            await pg.click('[data-tab="iv"]'); await pg.click('[data-iv="30,15,8"]'); await pg.click('[data-a="ivgo"]'); await pg.wait_for_timeout(2300)
            await shot("timer-iv", '[data-a="hide"]')
            await pg.click('[data-a="hide"]'); await pg.wait_for_timeout(1200)
            await shot("timer-hidden", "#tm-tab")
            await b.close()
        old = json.loads((OUT / "spots.json").read_text()) if (OUT / "spots.json").exists() else {}
        old.update(spots); (OUT / "spots.json").write_text(json.dumps(old, indent=1))
    finally:
        srv.terminate()

asyncio.run(main())
