"""Screenshots for Nellie's "add a new chore" tutorial (hub/tour/add-chore.html, Kyle 2026-11-29).
Real hub at 720x1280, Supabase writes blocked; kid_setup reads get one fake approved chore added for the last shot.
Run from the repo root:  python -I -X utf8 tools/newchore_shots.py"""
import asyncio, json, pathlib, subprocess, sys, time
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "hub" / "tour" / "img"
W, H = 720, 1280
FAKE = {"id": "chore:Nellie:demo", "kind": "chore", "kid": "Nellie", "title": "Fold the towels", "emoji": "🧺", "stars": 3,
        "data": {"extra": True, "often": "daily", "by": "Nellie", "ask": 3}, "removed": False, "sort": 60}

async def main():
    srv = subprocess.Popen([sys.executable, "-m", "http.server", "8821"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    spots = {}
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(channel="msedge")
            async def page(fake):
                ctx = await b.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
                pg = await ctx.new_page()
                async def guard(route):
                    r = route.request
                    if r.method not in ("GET", "HEAD", "OPTIONS"): return await route.abort()
                    if fake and "/kid_setup" in r.url:
                        resp = await route.fetch(); rows = await resp.json()
                        return await route.fulfill(response=resp, body=json.dumps(rows + [FAKE]))
                    await route.continue_()
                await pg.route(lambda u: "supabase.co" in u, guard)
                await pg.goto("http://localhost:8821/hub/?app=stars&kiosk=1", wait_until="networkidle")
                await pg.wait_for_timeout(2500)
                return ctx, pg
            async def shot(pg, name, *sels):
                rings = []
                for s in sels:
                    bb = await pg.locator(s).first.bounding_box()
                    if bb: rings.append([round((bb["x"] + bb["width"] / 2) / W * 100, 1), round((bb["y"] + bb["height"] / 2) / H * 100, 1), round(max(bb["width"], bb["height"]) / W * 100 + 4, 1)])
                await pg.screenshot(path=str(OUT / f"{name}.jpg"), type="jpeg", quality=74)
                spots[name] = rings; print(name, rings)

            ctx, pg = await page(False)
            await pg.locator(".k-Nellie .kx-list").evaluate("e => e.scrollTop = e.scrollHeight")
            await pg.wait_for_timeout(300)
            await shot(pg, "newchore-button", '[data-newchore="Nellie"]')
            await pg.locator('[data-newchore="Nellie"]').click(); await pg.wait_for_timeout(400)
            await pg.locator("#kx-newchore").evaluate("e => e.textContent = 'Fold the towels'")
            await pg.locator('[data-ask="3"]').click(); await pg.wait_for_timeout(300)
            await pg.locator("#kx-newchore").evaluate("e => e.textContent = 'Fold the towels'")
            await shot(pg, "newchore-sheet", '[data-act="newchore-send"]')
            await ctx.close()

            ctx, pg = await page(True)
            await pg.locator(".k-Nellie .kx-list").evaluate("e => e.scrollTop = e.scrollHeight")
            await pg.wait_for_timeout(300)
            await shot(pg, "newchore-listed", '.k-Nellie [data-chore="chore:Nellie:demo"]')
            await ctx.close()
            await b.close()
        old = json.loads((OUT / "spots.json").read_text()) if (OUT / "spots.json").exists() else {}
        old.update(spots); (OUT / "spots.json").write_text(json.dumps(old, indent=1))
    finally:
        srv.terminate()

asyncio.run(main())
