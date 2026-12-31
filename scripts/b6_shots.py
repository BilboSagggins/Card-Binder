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
        await say('lazy loaded before use:', "!document.getElementById('b6-src')")
        await shot('01-more', "tabGo('more')")
        await shot('02-more-find', "document.getElementById('more-q').value='sell'; moreFind('sell')", 600)
        await shot('03-settings', "moreFind(''); openSettings()", 1500)
        await shot('04-px-off', "setPxMode('off'); closeSettings(); tabGo('binder')", 1200)
        await pg.evaluate("setPxMode('on')")
        # card detail with history
        await pg.evaluate("(() => { const ps = getPagesArray(); for (let p = 0; p < ps.length; p++) { const i = ps[p].cards.findIndex(c => c && c.status !== 'needed' && +c.price > 20); if (i >= 0) { S.cur = p; render(); openInspect(p, i); return; } } })()")
        await pg.wait_for_timeout(5000)
        await pg.screenshot(path='ui/05-detail.png')
        await pg.evaluate("document.querySelector('#i-modal > div').scrollTop = 520"); await pg.wait_for_timeout(500); await pg.screenshot(path='ui/06-detail-chart.png')
        await say('detail chart:', "document.getElementById('i-hist').innerText.replace(/\\s+/g,' ').slice(0,200)")
        await say('printing:', "document.getElementById('i-print').hidden ? 'hidden' : document.getElementById('i-print').innerText.replace(/\\s+/g,' ')")
        await pg.evaluate("document.querySelector('#i-hist .seg button[data-r=\"All\"]') && document.querySelector('#i-hist .seg button[data-r=\"All\"]').click()"); await pg.wait_for_timeout(400)
        await pg.screenshot(path='ui/07-detail-all.png')
        await shot('08-detail-where', "inspTab('where'); document.querySelector('#i-modal > div').scrollTop = 400", 1500)
        await shot('09-detail-notes', "inspTab('notes'); document.querySelector('#i-modal > div').scrollTop = 400", 800)
        await shot('10-add', "closeInspect(); (() => { const ps = getPagesArray(); for (let p = 0; p < ps.length; p++) { const i = ps[p].cards.findIndex(c => !c); if (i >= 0 && !ps[p].locked) { S.cur = p; render(); openSearch(p, i); return; } } })()", 1500)
        await pg.evaluate("closeSearch()")
        # home
        await pg.evaluate("tabGo('home')"); await pg.wait_for_timeout(250); await pg.screenshot(path='ui/11-home-loading.png')
        await pg.wait_for_timeout(12000); await pg.screenshot(path='ui/12-home.png')
        await say('home chart:', "(document.getElementById('hm-chart')||{}).innerText")
        await say('home blocks:', "[...document.querySelectorAll('#hm-body .hm-blk')].map(b => b.dataset.hm + (b.hidden ? '(hidden)' : '') + (b.firstElementChild && b.firstElementChild.hidden ? '(sec hidden)' : '')).join(' ') + ' | prefs ' + JSON.stringify(hmPrefs())")
        await pg.evaluate("document.getElementById('hm-chart') && document.getElementById('hm-chart').scrollIntoView()"); await pg.wait_for_timeout(500); await pg.screenshot(path='ui/13-home-chart.png')
        # market
        await shot('14-market', "openMarket()", 9000)
        await say('brief:', "(document.querySelector('.mk-brief')||{}).innerText")
        await say('tiles:', "[...document.querySelectorAll('.mk-tile')].map(t => t.innerText.replace(/\\s+/g,' ')).join(' | ')")
        await pg.evaluate("document.querySelector('.mk-two') && document.querySelector('.mk-two').scrollIntoView()"); await pg.wait_for_timeout(500); await pg.screenshot(path='ui/15-market-movers.png')
        await pg.evaluate("document.querySelector('.mk-eras') && document.querySelector('.mk-eras').scrollIntoView()"); await pg.wait_for_timeout(500); await pg.screenshot(path='ui/16-market-sets.png')
        await shot('17-market-index', "mkIndex('chase100')", 1500)
        await say('set rows:', "document.querySelectorAll('.mk-set').length")
        await shot('18-market-set', "closeSheet(); (() => { const L = TCG_LISTS.pokemon; const g = L.sets.find(x => /Prismatic Evolutions/i.test(x[1])) || L.sets.find(x => /Surging Sparks/i.test(x[1])); mkSet(g[0]); })()", 5000)
        await pg.evaluate("document.getElementById('mks-ev') && document.getElementById('mks-ev').scrollIntoView()"); await pg.wait_for_timeout(400)
        await pg.evaluate("document.querySelector('.ev-box details') && (document.querySelector('.ev-box details').open = true)"); await pg.wait_for_timeout(400); await pg.screenshot(path='ui/19-pack-ev.png')
        await say('ev:', "(document.querySelector('.ev-box')||{}).innerText")
        await shot('20-product', "closeSheet(); (() => { const L = TCG_LISTS.pokemon; const pid = Object.keys(L.p).find(k => L.p[k][1] === 'Umbreon ex' && /161/.test(L.p[k][2])) || Object.keys(L.p)[0]; b6Product('pokemon', pid); })()", 4000)
        # watchlist (in memory)
        await pg.evaluate("""(() => { closeSheet(); const L = TCG_LISTS.pokemon; const ks = Object.keys(L.p).filter(k => +L.p[k][0] > 30).slice(0, 5); WL.items = {}; ks.forEach((k, i) => { WL.items['pokemon_' + k] = { list: 'pokemon', pid: k, name: L.p[k][1], set: L.groups[L.p[k][3]], num: L.p[k][2], price: Math.round(L.p[k][0] * [0.8, 1.2, 1, 0.9, 1.1][i]), at: Date.now() - 864e5 * 9 }; }); WL.loaded = true; })()""")
        await shot('21-watch', "closeMarket(); openWatch()", 3000)
        # sets / master set
        await shot('22-sets', "closeWatch(); openSetsPage()", 8000)
        await shot('23-master', "scOpen(0); setTimeout(() => b6Master(0), 600)", 6000)
        await say('master:', "(document.querySelector('#lb-sheet .sub')||{}).innerText")
        # sell + sold history
        await pg.evaluate("closeSheet(); closeSetsPage(); soldWatch()"); await pg.wait_for_timeout(2500)
        await pg.evaluate("""(() => { SOLD.list = { a: { name: 'Pikachu ex', set: 'Surging Sparks', num: '238/191', sold: 310, market: 295, paid: 180, date: '2026-12-20', where: 'eBay', at: 1 }, b: { name: 'Mew ex', set: '151', num: '205/165', sold: 42, market: 45, paid: null, date: '2026-12-02', where: 'show', at: 2 } }; })()""")
        await shot('24-sell', "openSellPage(); (() => { const ps = getPagesArray(); let k = 0; ps.forEach((pg, p) => pg.cards.forEach((c, s) => { if (c && c.status !== 'needed' && k < 3) { SE.pick.add(p + ':' + s); k++; } })); sePaint(); })()", 2500)
        await pg.evaluate("document.getElementById('se-sold').scrollIntoView()"); await pg.wait_for_timeout(500); await pg.screenshot(path='ui/25-sold-history.png')
        await shot('26-mark-sold', "b6MarkSold()", 1200)
        await shot('27-sold-page', "closeSheet(); closeSellPage(); openSold()", 1500)
        # lot
        await pg.evaluate("""(() => { closeSold(); LOT.cards = getPagesArray().flatMap(p => p.cards).filter(c => c && c.status !== 'needed').slice(0, 5).map(c => ({ name: c.name, set: c.set, number: c.number, price: +c.price || 0, img: c.thumb || c.image })); })()""")
        await shot('28-lot', "npOpen('qc-page'); lotPaint(); document.getElementById('qc-lot').scrollIntoView()", 1500)
        await pg.evaluate("npClose('qc-page')")
        # pack log pull rates
        await pg.evaluate("openPackPage()"); await pg.wait_for_timeout(800)
        await pg.evaluate("""(async () => { const L = await loadTcgList('pokemon'); const g = L.sets.find(x => /Surging Sparks/i.test(x[1])); const by = r => Object.entries(L.p).filter(([, e]) => e[3] === g[0] && e[4] === r).map(x => x[0]);
           const pulls = {}; by('Special Illustration Rare').slice(0, 1).forEach(p => pulls[p] = 1); by('Illustration Rare').slice(0, 3).forEach(p => pulls[p] = 1); by('Double Rare').slice(0, 5).forEach(p => pulls[p] = 1); by('Ultra Rare').slice(0, 1).forEach(p => pulls[p] = 1);
           PK.list = { a1: { list: 'pokemon', gid: g[0], set: g[1], kind: 'Booster box', packs: 36, cost: 160, date: '2026-12-20', pulls } }; pkPaint(); })()""")
        await pg.wait_for_timeout(3000); await pg.evaluate("document.getElementById('pk-rates') && document.getElementById('pk-rates').scrollIntoView()"); await pg.wait_for_timeout(400); await pg.screenshot(path='ui/29-pull-rates.png')
        await say('rates:', "(document.getElementById('pk-rates')||{}).innerText")
        # csv export (download)
        async with pg.expect_download() as dl:
            await pg.evaluate("closePackPage(); exportCSV()")
        d = await dl.value; path = await d.path(); txt = open(path, encoding='utf-8-sig').read().splitlines(); print('csv rows:', len(txt), '|', txt[0][:120], '|', txt[1][:160] if len(txt) > 1 else '')
        async with pg.expect_download() as dl:
            await pg.evaluate("(() => { const ps = getPagesArray(); let k = 0; SE.pick.clear(); ps.forEach((pg, p) => pg.cards.forEach((c, s) => { if (c && c.status !== 'needed' && k < 2) { SE.pick.add(p + ':' + s); k++; } })); ebayCSV(); })()")
        d = await dl.value; path = await d.path(); txt = open(path, encoding='utf-8').read().splitlines(); print('ebay:', '\n'.join(t[:200] for t in txt[4:7]))
        await pg.wait_for_timeout(400); await pg.screenshot(path='ui/30-ebay.png')
        print('errors:', logs[:15]); await b.close()
asyncio.run(main()); srv.terminate()
