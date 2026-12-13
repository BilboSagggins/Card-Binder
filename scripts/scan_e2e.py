import asyncio, json, time, subprocess, urllib.request, io
from PIL import Image, ImageOps, ImageFilter, ImageEnhance, ImageDraw
from playwright.async_api import async_playwright
# the live card scanner with a fake camera "filming" one card held in the frame (portrait 1440 x 1920, like a phone)
P = json.load(open('site/prices/pokemon.json'))['p']
WANT = [('Charizard ex', '199/165'), ('Pikachu ex', '238/191'), ('Umbreon ex', '161/131')]
cards = []
for nm, num in WANT:
    pid = next((k for k, e in P.items() if e[1] == nm and e[2] == num), None)
    if pid: cards.append((pid, nm, num))
print('cards', cards)
VW, VH = 1440, 1920
srv = subprocess.Popen(['python3', '-m', 'http.server', '8123', '--directory', 'site'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1.5)
NOWRITE = """(() => { const t = setInterval(() => { try { const R = firebase.database.Reference.prototype; if (!R) return; clearInterval(t);
  for (const k of ['set', 'update', 'remove', 'push', 'transaction', 'setWithPriority']) R[k] = function () { console.log('BLOCKED WRITE ' + k); return Promise.resolve(); }; } catch (e) {} }, 5); })();"""
def make_cam(pid, i):
    raw = urllib.request.urlopen(urllib.request.Request(f'https://tcgplayer-cdn.tcgplayer.com/product/{pid}_in_1000x1000.jpg', headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
    im = Image.open(io.BytesIO(raw)).convert('RGB')
    bbox = ImageOps.invert(im).getbbox(); im = im.crop(bbox) if bbox else im
    h = VH * 0.8; w = h * 63 / 88
    if w > VW * 0.8: w = VW * 0.8; h = w * 88 / 63
    # a little smaller than the frame and slightly soft, like a real phone picture of a card on a table
    s = 0.94; cw, ch = int(w * s), int(h * s)
    card = im.resize((cw, ch)); card = ImageEnhance.Contrast(card).enhance(0.8); card = ImageEnhance.Brightness(card).enhance(0.9)
    glare = Image.new('L', card.size, 0); ImageDraw.Draw(glare).ellipse((cw * .15, ch * .05, cw * .7, ch * .35), fill=110); glare = glare.filter(ImageFilter.GaussianBlur(60))
    card = Image.composite(Image.new('RGB', card.size, (255, 255, 255)), card, glare)
    frame = Image.new('RGB', (VW, VH), (38, 34, 30)); frame.paste(card, ((VW - cw) // 2 + 25, (VH - ch) // 2 - 20))
    frame = frame.rotate(3, resample=Image.BICUBIC, fillcolor=(38, 34, 30)).filter(ImageFilter.GaussianBlur(2))
    b = io.BytesIO(); frame.save(b, 'JPEG', quality=55); frame = Image.open(b).convert('RGB')
    frame.save(f'scan-frame-{i}.jpg', quality=80)
    Y = frame.convert('YCbCr'); yy, cb, cr = Y.split(); cb = cb.resize((VW // 2, VH // 2)); cr = cr.resize((VW // 2, VH // 2))
    with open(f'/tmp/card{i}.y4m', 'wb') as f:
        f.write(f'YUV4MPEG2 W{VW} H{VH} F10:1 Ip A1:1 C420jpeg\n'.encode())
        for _ in range(4): f.write(b'FRAME\n' + yy.tobytes() + cb.tobytes() + cr.tobytes())
async def one(p, i, pid, nm, num):
    make_cam(pid, i)
    b = await p.chromium.launch(args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', f'--use-file-for-fake-video-capture=/tmp/card{i}.y4m'])
    ctx = await b.new_context(**p.devices['Pixel 7']); await ctx.grant_permissions(['camera'], origin='http://localhost:8123')
    pg = await ctx.new_page(); logs = []; pg.on('console', lambda m: logs.append(m.text)); pg.on('pageerror', lambda e: logs.append('PAGEERROR ' + str(e)))
    await pg.add_init_script(NOWRITE); await pg.add_init_script("localStorage.setItem('cardBinder.unlocked', JSON.stringify(['kyle']));")
    await pg.goto('http://localhost:8123/'); await pg.wait_for_function("!document.getElementById('landing').classList.contains('booting')", timeout=60000)
    await pg.evaluate("document.querySelector('.lb-scene .bk[data-user=\"kyle\"]').click()"); await pg.wait_for_function("typeof S !== 'undefined' && S.loadedFor", timeout=60000)
    await pg.evaluate("openSearch(0, 0); setMode('scan')"); await pg.wait_for_timeout(400)
    t0 = time.time(); await pg.evaluate("scLiveStart()")
    seen = []
    for _ in range(400):
        await pg.wait_for_timeout(300)
        t = await pg.evaluate("document.getElementById('scan-live').hidden ? 'DONE' : document.getElementById('scan-live-t').textContent")
        if not seen or seen[-1] != t: seen.append(t)
        if t == 'DONE': break
        if i == 0 and len(seen) == 3: await pg.screenshot(path='scan-live.png')
    took = time.time() - t0
    if seen[-1] != 'DONE':
        print(f'{nm}: not done after {took:.0f}s; using Show matches'); await pg.evaluate("scLiveUse()")
    await pg.wait_for_timeout(2500)
    top = await pg.evaluate("[...document.querySelectorAll('#results > *')].slice(0, 3).map(e => e.innerText.replace(/\\s+/g, ' ').slice(0, 90))")
    print(f'--- {nm} {num}: {took:.1f}s | status: {await pg.evaluate("document.getElementById(\'scan-status\').textContent")}')
    print('   steps:', seen[:12]); print('   top results:', top)
    print('   log:', [l for l in logs if l.startswith('scan live')][:6]); print('   camera off:', await pg.evaluate("!SCL.stream"), '| errors:', [l for l in logs if 'rror' in l][:4])
    if i == 0: await pg.screenshot(path='scan-results.png')
    await pg.evaluate("closeSearch()"); print('   closed ok, camera off:', await pg.evaluate("!SCL.stream"))
    await b.close()
async def main():
    async with async_playwright() as p:
        for i, (pid, nm, num) in enumerate(cards):
            try: await one(p, i, pid, nm, num)
            except Exception as e: print(nm, 'FAILED', e)
asyncio.run(main()); srv.terminate()
