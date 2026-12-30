import asyncio, subprocess, time, os
from playwright.async_api import async_playwright
srv = subprocess.Popen(['python3', '-m', 'http.server', '8123', '--directory', 'site'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1.5)
NOWRITE = """(() => { const t = setInterval(() => { try { const R = firebase.database.Reference.prototype; if (!R) return; clearInterval(t);
  for (const k of ['set', 'update', 'remove', 'push', 'transaction', 'setWithPriority']) R[k] = function () { return Promise.resolve(); }; } catch (e) {} }, 5); })();"""
os.makedirs('ui', exist_ok=True)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(**p.devices['Pixel 7']); pg = await ctx.new_page(); logs = []
        pg.on('pageerror', lambda e: logs.append('PAGEERROR ' + str(e)))
        await pg.add_init_script(NOWRITE); await pg.add_init_script("localStorage.setItem('cardBinder.unlocked', JSON.stringify(['kyle']));")
        await pg.goto('http://localhost:8123/'); await pg.wait_for_function("!document.getElementById('landing').classList.contains('booting')", timeout=60000)
        await pg.evaluate("document.querySelector('.lb-scene .bk[data-user=\"kyle\"]').click()"); await pg.wait_for_function("typeof S !== 'undefined' && S.loadedFor", timeout=60000)
        await pg.wait_for_timeout(3000)
        await pg.evaluate("tabGo('home')"); await pg.wait_for_timeout(8000)
        for t in ['midnight', 'ember', 'forest', 'ocean', 'holo']:
            await pg.evaluate(f"applyTheme('{t}', false)"); await pg.wait_for_timeout(600)
            await pg.evaluate("tabGo('home')" if t == 'midnight' else "0"); await pg.wait_for_timeout(300)
            await pg.screenshot(path=f'ui/th-{t}-home.png')
            await pg.evaluate("tabGo('binder')"); await pg.wait_for_timeout(1200); await pg.screenshot(path=f'ui/th-{t}-binder.png')
            await pg.evaluate("tabGo('home')"); await pg.wait_for_timeout(1500)
        await pg.evaluate("openThemes()"); await pg.wait_for_timeout(800); await pg.screenshot(path='ui/th-picker.png')
        print('errors:', logs[:8]); await b.close()
asyncio.run(main()); srv.terminate()
