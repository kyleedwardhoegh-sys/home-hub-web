"""Screenshots for the tour's "where to tap" slides (Kyle 2026-11-29).
Drives the real hub locally at 720x1280 with Supabase writes blocked (reads are live, so chores/values are real),
saves hub/tour/img/<name>.jpg plus hub/tour/img/spots.json (tap-ring positions as % of the image).
Run from the repo root:  python -I -X utf8 tools/tour_shots.py   (re-run whenever the screens change)"""
import asyncio, datetime, json, pathlib, subprocess, sys, time
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "hub" / "tour" / "img"
W, H = 720, 1280
SUN_AM = datetime.datetime(2026, 12, 6, 7, 30)    # a future day: no real check-ins yet
MON_PM = datetime.datetime(2026, 12, 7, 15, 30)

async def guard(route):
    if route.request.method in ("GET", "HEAD", "OPTIONS"): await route.continue_()
    else: await route.abort()

async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    srv = subprocess.Popen([sys.executable, "-m", "http.server", "8820"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    spots = {}
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(channel="msedge")

            async def page(clock, q):
                ctx = await b.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
                pg = await ctx.new_page()
                await pg.route(lambda u: "supabase.co" in u, guard)
                await pg.clock.install(time=clock)
                await pg.goto(f"http://localhost:8820/hub/{q}", wait_until="networkidle")
                await pg.wait_for_timeout(2200)
                return ctx, pg

            async def shot(pg, name, *sels):
                rings = []
                for s in sels:
                    el = pg.locator(s).first
                    bb = await el.bounding_box()
                    if bb: rings.append([round((bb["x"] + bb["width"] / 2) / W * 100, 1), round((bb["y"] + bb["height"] / 2) / H * 100, 1),
                                         round(max(bb["width"], bb["height"]) / W * 100 + 4, 1)])
                await pg.screenshot(path=str(OUT / f"{name}.jpg"), type="jpeg", quality=72)
                spots[name] = rings
                print(name, rings)

            # 1 home → Stars
            ctx, pg = await page(SUN_AM, "?kiosk=1")
            await shot(pg, "home-stars", '[data-app="stars"]')
            await shot(pg, "home-training", '[data-app="training"]')
            await shot(pg, "home-bar", "#homebar")
            # Control Center: pull down from the top-right corner
            await pg.mouse.move(W - 40, 20); await pg.mouse.down(); await pg.mouse.move(W - 40, 220, steps=8); await pg.mouse.up()
            await pg.wait_for_timeout(600)
            await shot(pg, "cc-open", '[data-cc="tour"]')
            await ctx.close()

            # 2 Stars board → Check in & spin, chore circle, shop, training, extra
            ctx, pg = await page(SUN_AM, "?app=stars&kiosk=1")
            await shot(pg, "stars-checkin", '[data-ci="Nellie"]', '[data-ci="Nash"]')
            await shot(pg, "stars-chore", '[data-chore="chore:bed"][data-k="Nellie"] .kx-check')
            await shot(pg, "stars-shop", '[data-shop="Nellie"]', '[data-shop="Nash"]')
            await pg.locator('[data-act="training"][data-k="Nash"]').scroll_into_view_if_needed()
            await shot(pg, "stars-training", '[data-act="training"][data-k="Nash"]')
            await pg.locator('[data-extra="Nash"]').scroll_into_view_if_needed()
            await shot(pg, "stars-extra", '[data-extra="Nash"]')
            # the wheel
            await pg.locator('[data-ci="Nellie"]').dispatch_event("click"); await pg.wait_for_timeout(900)
            await shot(pg, "wheel", '[data-act="spin"]')
            await pg.locator('[data-act="spin"]').click(); await pg.wait_for_timeout(4500)
            await shot(pg, "wheel-result")
            await ctx.close()

            # 3 shop sheet
            ctx, pg = await page(SUN_AM, "?app=stars&kiosk=1")
            await pg.locator('[data-shop="Nash"]').dispatch_event("click"); await pg.wait_for_timeout(900)
            await shot(pg, "shop")
            await ctx.close()

            # 4 after-school scratch-off (a school day, 3:30 PM)
            ctx, pg = await page(MON_PM, "?app=stars&kiosk=1")
            await shot(pg, "stars-scratch", '[data-sc="Nellie"]', '[data-sc="Nash"]')
            await pg.locator('[data-sc="Nash"]').dispatch_event("click"); await pg.wait_for_timeout(900)
            cv = pg.locator("canvas").first; bb = await cv.bounding_box()
            if bb:   # scratch part of it so the picture shows what happens
                await pg.mouse.move(bb["x"] + 30, bb["y"] + bb["height"] / 2); await pg.mouse.down()
                await pg.mouse.move(bb["x"] + bb["width"] * .6, bb["y"] + bb["height"] / 2, steps=12); await pg.mouse.up()
            await shot(pg, "scratch", "canvas")
            await ctx.close()
            await b.close()
    finally:
        srv.terminate()
    (OUT / "spots.json").write_text(json.dumps(spots, indent=1), encoding="utf-8")

asyncio.run(main())
