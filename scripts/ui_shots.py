import asyncio, subprocess, time, os
from playwright.async_api import async_playwright
# screenshots of the redesign test copy (site/v2/) at phone size, with Kyle's real binder; database writes are blocked
srv = subprocess.Popen(['python3', '-m', 'http.server', '8123', '--directory', 'site'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1.5)
NOWRITE = """(() => { const t = setInterval(() => { try { const R = firebase.database.Reference.prototype; if (!R) return; clearInterval(t);
  for (const k of ['set', 'update', 'remove', 'push', 'transaction', 'setWithPriority']) R[k] = function () { console.log('BLOCKED WRITE ' + k); return Promise.resolve(); }; } catch (e) {} }, 5); })();"""
os.makedirs('ui', exist_ok=True)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(**p.devices['Pixel 7']); pg = await ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text)); pg.on('pageerror', lambda e: logs.append('PAGEERROR ' + str(e)))
        await pg.add_init_script(NOWRITE); await pg.add_init_script("localStorage.setItem('cardBinder.unlocked', JSON.stringify(['kyle']));")
        await pg.goto('http://localhost:8123/'); await pg.wait_for_function("!document.getElementById('landing').classList.contains('booting')", timeout=60000)
        await pg.wait_for_timeout(1500); await pg.screenshot(path='ui/01-shelf.png')
        await pg.evaluate("document.querySelector('.lb-scene .bk[data-user=\"kyle\"]').click()"); await pg.wait_for_function("typeof S !== 'undefined' && S.loadedFor", timeout=60000)
        await pg.wait_for_timeout(3500); await pg.screenshot(path='ui/02-binder.png')
        async def shot(name, js, wait=1200, full=False):
            try:
                await pg.evaluate(js); await pg.wait_for_timeout(wait); await pg.screenshot(path=f'ui/{name}.png', full_page=full)
            except Exception as e: print(name, 'FAILED', e)
        await shot('03-page-menu', "togglePgMenu(true)", 500)
        await shot('04-binder-3x3-own', "togglePgMenu(false); go(1)", 900)
        await shot('05-home', "tabGo('home')", 9000)
        print('recs:', await pg.evaluate("(RC.prof ? 'profile: ' + JSON.stringify({sp: RC.prof.sp.slice(0, 8), tr: RC.prof.tr.slice(0, 4), rar: RC.prof.rar.slice(0, 5), lo: RC.prof.lo, hi: RC.prof.hi}) + '\\n' : '') + (RC.ranked || []).slice(0, 24).map(r => r.e[1] + ' ' + r.e[2] + ' $' + r.e[0] + ' [' + r.set + '] ' + r.e[4] + ' :: ' + r.why.join(' / ')).join('\\n')"))
        await pg.evaluate("document.getElementById('hm-rec').scrollIntoView()"); await pg.wait_for_timeout(1500); await pg.screenshot(path='ui/05b-foryou.png')
        await shot('05c-foryou-sheet', "rcOpen(0)", 1500)
        await pg.evaluate("closeSheet(); rcSetRange([0, 25])"); await pg.wait_for_timeout(3000)
        print('under 25:', await pg.evaluate("RC.ranked.slice(0, 8).map(r => r.e[1] + ' $' + r.e[0]).join(' | ')"))
        await pg.evaluate("document.getElementById('hm-rec').scrollIntoView()"); await pg.wait_for_timeout(1200); await pg.screenshot(path='ui/05d-foryou-under25.png')
        await pg.evaluate("rcSetRange([300, Infinity])"); await pg.wait_for_timeout(3000)
        print('300+:', await pg.evaluate("RC.ranked.slice(0, 8).map(r => r.e[1] + ' $' + r.e[0]).join(' | ')"))
        await pg.evaluate("rcSetRange(null)"); await pg.wait_for_timeout(2500)
        await pg.evaluate("closeSheet(); document.getElementById('home-page').scrollTop = 0"); await pg.wait_for_timeout(300)
        await pg.evaluate("document.getElementById('home-page').scrollTop = 700"); await pg.wait_for_timeout(500); await pg.screenshot(path='ui/06-home-2.png')
        await pg.evaluate("document.getElementById('home-page').scrollTop = 1500"); await pg.wait_for_timeout(500); await pg.screenshot(path='ui/07-home-3.png')
        await shot('08-more', "tabGo('more')", 800)
        await shot('08b-ideas', "openIdeas()", 30000)
        print('ideas:', await pg.evaluate("(ID.ideas || []).map(d => d.kind + ': ' + d.title + ' (' + d.list.length + ') ' + d.list.slice(0, 9).map(x => x.c.name).join(', ')).join('\\n')"))
        print('themes loaded:', await pg.evaluate("ID_THEMES ? ID_THEMES.length : String(ID_THEMES)"))
        print('art debug:', await pg.evaluate("ID.debug ? ID.debug.z.filter(Boolean).slice(0, 50).map(r => { const i = r.indexOf(Math.max(...r)); return ID.debug.th[i] + ' ' + r[i].toFixed(3); }).join(' | ') : 'none'"))
        await shot('08c-idea-open', "idOpen(0)", 1500)
        await pg.evaluate("closeSheet(); closeIdeas()")
        await shot('09-need', "tabGo('need')", 2500)
        await shot('10-prices', "tabGo('prices')", 2500)
        await shot('11-binder-coll', "tabGo('binder'); tabGo('coll')", 1500)
        await shot('12-share-sheet', "tabGo('binder'); openShareSheet()", 900)
        await shot('13-inspect', "closeSheet(); (() => { const ps = getPagesArray(); for (let p = 0; p < ps.length; p++) { const i = ps[p].cards.findIndex(Boolean); if (i >= 0) { S.cur = p; render(); openInspect(p, i); return; } } })()", 1500)
        await shot('14-search', "closeInspect(); (() => { const ps = getPagesArray(); const i = ps[S.cur].cards.findIndex(c => !c); openSearch(S.cur, i < 0 ? 0 : i); })()", 1500)
        await shot('15-who-menu', "closeSearch(); toggleWhoMenu(true)", 500)
        print('home text:', (await pg.evaluate("document.getElementById('hm-body').innerText"))[:1500])
        print('errors:', [l for l in logs if 'rror' in l or 'PAGEERROR' in l][:12])
        await b.close()
asyncio.run(main()); srv.terminate()
