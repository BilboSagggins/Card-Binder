import asyncio, subprocess, time, os, io, json, urllib.request
from PIL import Image, ImageFilter, ImageEnhance
from playwright.async_api import async_playwright
srv = subprocess.Popen(['python3', '-m', 'http.server', '8123', '--directory', 'site'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1.5)
NOWRITE = """(() => { const t = setInterval(() => { try { const R = firebase.database.Reference.prototype; if (!R) return; clearInterval(t);
  for (const k of ['set', 'update', 'remove', 'transaction', 'setWithPriority']) R[k] = function () { return Promise.resolve(); };
  const push = R.push; R.push = function () { const r = push.call(this); r.set = () => Promise.resolve(); return r; }; } catch (e) {} }, 5); })();"""
os.makedirs('ui', exist_ok=True)
# a fake camera filming one card (Charizard ex 199/165) held in the frame
P = json.load(open('site/prices/pokemon.json'))['p']
pid = next(k for k, e in P.items() if e[1] == 'Charizard ex' and e[2] == '199/165')
raw = urllib.request.urlopen(urllib.request.Request(f'https://tcgplayer-cdn.tcgplayer.com/product/{pid}_in_1000x1000.jpg', headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
from PIL import ImageOps
im = Image.open(io.BytesIO(raw)).convert('RGB'); bb = ImageOps.invert(im).getbbox(); im = im.crop(bb) if bb else im
VW, VH = 1440, 1920; h = VH * 0.8 * 0.94; w = h * 63 / 88
fr = Image.new('RGB', (VW, VH), (40, 36, 32)); fr.paste(ImageEnhance.Contrast(im.resize((int(w), int(h)))).enhance(.85), ((VW - int(w)) // 2, (VH - int(h)) // 2)); fr = fr.filter(ImageFilter.GaussianBlur(1.5))
Y = fr.convert('YCbCr'); yy, cb, cr = Y.split(); cb = cb.resize((VW // 2, VH // 2)); cr = cr.resize((VW // 2, VH // 2))
with open('/tmp/qc.y4m', 'wb') as f:
    f.write(f'YUV4MPEG2 W{VW} H{VH} F10:1 Ip A1:1 C420jpeg\n'.encode())
    for _ in range(4): f.write(b'FRAME\n' + yy.tobytes() + cb.tobytes() + cr.tobytes())
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', '--use-file-for-fake-video-capture=/tmp/qc.y4m'])
        ctx = await b.new_context(**p.devices['Pixel 7']); await ctx.grant_permissions(['camera'], origin='http://localhost:8123'); pg = await ctx.new_page(); logs = []
        pg.on('pageerror', lambda e: logs.append('PAGEERROR ' + str(e)))
        await pg.add_init_script(NOWRITE); await pg.add_init_script("localStorage.setItem('cardBinder.unlocked', JSON.stringify(['kyle']));")
        await pg.goto('http://localhost:8123/'); await pg.wait_for_function("!document.getElementById('landing').classList.contains('booting')", timeout=60000)
        await pg.evaluate("document.querySelector('.lb-scene .bk[data-user=\"kyle\"]').click()"); await pg.wait_for_function("typeof S !== 'undefined' && S.loadedFor", timeout=60000)
        await pg.wait_for_timeout(3000)
        async def shot(name, js, wait=1500):
            try: await pg.evaluate(js); await pg.wait_for_timeout(wait); await pg.screenshot(path=f'ui/{name}.png')
            except Exception as e: print(name, 'FAILED', e)
        # what I paid: a few paid prices (in memory only)
        await pg.evaluate("(() => { const ps = getPagesArray(); let k = 0; ps.forEach(pg => pg.cards.forEach(c => { if (c && c.status !== 'needed' && +c.price > 5 && k < 6) { c.paid = Math.round(c.price * [0.6, 1.3, 0.8, 1.1, 0.5, 0.9][k]); k++; } })); })()")
        await shot('b5-01-paid', "openPaidPage()")
        await shot('b5-02-inspect', "closePaidPage(); (() => { const ps = getPagesArray(); for (let p = 0; p < ps.length; p++) { const i = ps[p].cards.findIndex(c => c && c.paid); if (i >= 0) { S.cur = p; render(); openInspect(p, i); return; } } })()", 1500)
        await pg.evaluate("document.querySelector('#i-modal > div').scrollTop = 9999"); await pg.wait_for_timeout(400); await pg.screenshot(path='ui/b5-03-inspect-paid.png')
        await shot('b5-04-sell', "closeInspect(); openSellPage(); (() => { const ps = getPagesArray(); let k = 0; ps.forEach((pg, p) => pg.cards.forEach((c, s) => { if (c && c.status !== 'needed' && k < 4) { SE.pick.add(p + ':' + s); k++; } })); sePaint(); })()")
        # shop list with a budget
        await shot('b5-05-shop', "closeSellPage(); tabGo('prices'); pcMode('shop'); document.getElementById('cs-q').value = 'charizard'; csRender()", 7000)
        await pg.evaluate("""(() => { const ks = Object.keys(SL.reg).slice(0, 6); ks.forEach((k, i) => { const r = SL.reg[k]; SL.items[k] = { name: r.it[0], num: r.it[1], label: r.it[2], set: r.it[3], ja: 0, product: r.it[5], cond: r.v[0], printing: r.v[1] || '', price: r.v[2], img: r.img, market: r.mk, game: 'pokemon', got: i === 0 }; }); localStorage.setItem(slBudgetKey(), '150'); })()""")
        await shot('b5-06-budget', "openShopList()", 2500)
        print('budget:', await pg.evaluate("document.querySelector('.sl-bud') ? document.querySelector('.sl-bud').innerText : 'none'"))
        # quick compare with the fake camera
        await shot('b5-07-qc', "closeShopList(); tabGo('home'); openQuickCompare()", 2000)
        for i in range(90):
            await pg.wait_for_timeout(1000)
            if await pg.evaluate("!!document.querySelector('.qc-card')"): break
        print('qc:', await pg.evaluate("document.querySelector('.qc-card') ? document.querySelector('.qc-card').innerText.replace(/\\s+/g, ' ').slice(0, 300) : document.getElementById('qc-t').textContent"))
        await pg.evaluate("document.getElementById('qc-ask') && (document.getElementById('qc-ask').value = 260, document.getElementById('qc-ask').dispatchEvent(new Event('input')))"); await pg.wait_for_timeout(300)
        await pg.screenshot(path='ui/b5-08-qc-found.png', full_page=False)
        await pg.evaluate("document.getElementById('qc-res').scrollIntoView()"); await pg.wait_for_timeout(500); await pg.screenshot(path='ui/b5-09-qc-res.png')
        # pack log (in memory)
        await pg.evaluate("closeQuickCompare(); openPackPage()"); await pg.wait_for_timeout(800)
        await pg.evaluate("""(async () => { const L = await loadTcgList('pokemon'); const g = L.sets.find(x => /Phantasmal/i.test(x[1])) || L.sets[0]; const pids = Object.entries(L.p).filter(([, e]) => e[3] === g[0] && +e[0] > 1).slice(0, 3).map(x => x[0]);
           PK.list = { a1: { list: 'pokemon', gid: g[0], set: g[1], kind: 'Elite Trainer Box', packs: 9, cost: 49.99, date: '2026-12-20', pulls: Object.fromEntries(pids.map(p => [p, 1])) }, a2: { list: 'pokemon', gid: g[0], set: g[1], kind: 'Booster pack', packs: 1, cost: 4.99, date: '2026-12-28', pulls: {} } }; pkPaint(); })()""")
        await pg.wait_for_timeout(2500); await pg.screenshot(path='ui/b5-10-packs.png')
        await shot('b5-11-pack-open', "pkOpen('a1')", 2500)
        await shot('b5-12-pack-new', "closeSheet(); pkNew()", 2500)
        print('errors:', logs[:10]); await b.close()
asyncio.run(main()); srv.terminate()
