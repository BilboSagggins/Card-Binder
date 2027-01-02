import asyncio, subprocess, time, os, json
from playwright.async_api import async_playwright
srv = subprocess.Popen(['python3', '-m', 'http.server', '8123', '--directory', 'site'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1.5)
NOWRITE = """(() => { const t = setInterval(() => { try { const R = firebase.database.Reference.prototype; if (!R) return; clearInterval(t);
  for (const k of ['set', 'update', 'remove', 'transaction', 'setWithPriority']) R[k] = function () { return Promise.resolve(); };
  const push = R.push; R.push = function () { const r = push.call(this); r.set = () => Promise.resolve(); return r; }; } catch (e) {} }, 5); })();"""
os.makedirs('ui', exist_ok=True)
for f in os.listdir('ui'): os.remove('ui/' + f)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(**p.devices['Pixel 7']); pg = await ctx.new_page(); logs = []
        pg.on('pageerror', lambda e: logs.append('PAGEERROR ' + str(e)))
        pg.on('console', lambda m: logs.append('CONSOLE ' + m.text) if m.type == 'error' and 'favicon' not in m.text else None)
        await pg.add_init_script(NOWRITE); await pg.add_init_script("localStorage.setItem('cardBinder.unlocked', JSON.stringify(['kyle']));")
        await pg.goto('http://localhost:8123/'); await pg.wait_for_function("!document.getElementById('landing').classList.contains('booting')", timeout=60000)
        await pg.evaluate("document.querySelector('.lb-scene .bk[data-user=\"kyle\"]').click()"); await pg.wait_for_function("typeof S !== 'undefined' && S.loadedFor", timeout=60000)
        await pg.wait_for_timeout(3000)
        async def shot(name, js, wait=1500, full=False):
            try:
                if js: await pg.evaluate(js)
                await pg.wait_for_timeout(wait); await pg.screenshot(path=f'ui/{name}.png', full_page=full)
            except Exception as e: print(name, 'FAILED', str(e)[:300])
        async def say(label, js):
            try: print(label, await pg.evaluate(js))
            except Exception as e: print(label, 'FAILED', str(e)[:300])
        await pg.evaluate("(() => { const ps = getPagesArray(); for (let p = 0; p < ps.length; p++) { const i = ps[p].cards.findIndex(c => c && c.status !== 'needed' && +c.price > 5 && c.source !== 'custom'); if (i >= 0) { S.cur = p; render(); openInspect(p, i); window._ps = [p, i]; return; } } })()")
        await pg.wait_for_timeout(1500); await pg.evaluate("inspTab('notes')"); await pg.wait_for_timeout(300)
        await pg.evaluate("document.querySelector('#i-paid').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300); await pg.screenshot(path='ui/p1-detail.png')
        await pg.evaluate("document.querySelector('#i-paid [data-paid=pulled]').click()"); await pg.wait_for_timeout(600); await pg.screenshot(path='ui/p2-pulled.png')
        await say('card after pulled:', "JSON.stringify((c => ({paid: c.paid, pulled: c.pulled}))(getPagesArray()[_ps[0]].cards[_ps[1]])) + ' | ' + document.getElementById('i-paid').innerText.replace(/\\s+/g,' ')")
        await pg.evaluate("document.querySelector('#i-paid [data-paid=\"0\"]').click()"); await pg.wait_for_timeout(500)
        await say('card after $0:', "JSON.stringify((c => ({paid: c.paid, pulled: c.pulled}))(getPagesArray()[_ps[0]].cards[_ps[1]]))")
        await pg.evaluate("(() => { const i = document.getElementById('i-paid-in'); i.value = '0'; i.onchange(); })()"); await pg.wait_for_timeout(400)
        await say('typed 0:', "JSON.stringify(getPagesArray()[_ps[0]].cards[_ps[1]].paid)")
        await pg.evaluate("closeInspect(); openPaidPage()"); await pg.wait_for_timeout(1200); await pg.screenshot(path='ui/p3-paidpage.png')
        await pg.evaluate("document.querySelector('.pd-q button[data-p][data-paid=pulled]').click()"); await pg.wait_for_timeout(800); await pg.screenshot(path='ui/p4-paidpage2.png')
        await say('paid page:', "document.getElementById('paid-body').innerText.slice(0,400).replace(/\\s+/g,' ')")
        print('errors:', logs[:15]); await b.close()
asyncio.run(main()); srv.terminate()
