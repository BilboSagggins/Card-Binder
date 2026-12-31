#!/usr/bin/env python3
"""Price history for the charts: hist/<game>/<groupId>.json, one file per set.

  { "w": ["2024-02-08", ...],          weekly dates (older history)
    "d": ["2026-11-26", ...],          daily dates (the last DAYS days)
    "p": { "<productId>": [[weekly prices...], [daily prices...]] } }   null = no price that day

Cards and sealed products are both kept (sealed for the sealed index and pack value), but only
those worth at least MIN at some point, so the files stay small.

  python3 scripts/build-history.py --backfill   one-time: TCGCSV's daily archive (Feb 2024 on), weekly + last DAYS days
  python3 scripts/build-history.py              daily: add today's prices from prices/<game>.json

When a day falls out of the daily window it moves to the weekly list if it is a week or more after
the last weekly date, so the weekly history keeps growing by itself.

Also writes hist/index.json: market indexes (Chase 100, Modern sealed 100) and every set's total value over time.
"""
import datetime, glob, json, os, shutil, subprocess, sys, tempfile, time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "hist")
PRICES = os.path.join(ROOT, "prices")
GAMES = {"pokemon": 3, "pokemon-jp": 85, "onepiece": 68}
DAYS = 35
MIN = 0.5
FIRST = datetime.date(2024, 2, 8)
PREFER = ["Holofoil", "Normal", "Foil", "Reverse Holofoil", "1st Edition Holofoil", "1st Edition", "Unlimited Holofoil", "Unlimited"]


def rnd(v):
    if v is None:
        return None
    v = float(v)
    return round(v) if v >= 100 else round(v, 2)


def pick(rows):
    by = {r.get("subTypeName") or "": r for r in rows}
    order = PREFER + [k for k in by if k not in PREFER]
    for f in ("marketPrice", "midPrice"):
        for k in order:
            r = by.get(k)
            if r and r.get(f) is not None:
                return rnd(r[f])
    return None


def today_lists():
    """productId -> (groupId, today's price) for every game, cards and sealed."""
    out = {}
    for game in list(GAMES) + ["pokemon-zh"]:
        cur = {}
        for suffix, gi in (("", 3), ("-sealed", 2)):
            path = os.path.join(PRICES, f"{game}{suffix}.json")
            if not os.path.exists(path):
                continue
            for pid, e in json.load(open(path, encoding="utf-8"))["p"].items():
                cur[pid] = (e[gi], rnd(e[0]))
        out[game] = cur
    return out


def load(game, gid):
    path = os.path.join(OUT, game, f"{gid}.json")
    if os.path.exists(path):
        try:
            return json.load(open(path))
        except Exception:
            pass
    return {"w": [], "d": [], "p": {}}


def save(game, gid, h):
    os.makedirs(os.path.join(OUT, game), exist_ok=True)
    # drop products that never reached MIN
    h["p"] = {k: v for k, v in h["p"].items() if any(x is not None and x >= MIN for x in v[0] + v[1])}
    if not h["p"]:
        return
    with open(os.path.join(OUT, game, f"{gid}.json"), "w") as f:
        json.dump(h, f, separators=(",", ":"))


def add_day(h, day, prices):
    """prices: productId -> price for this set on `day` (an ISO date)."""
    if day in h["d"] or (h["w"] and day <= h["w"][-1]) or (h["d"] and day < h["d"][-1]):
        return
    nw, nd = len(h["w"]), len(h["d"])
    for pid, v in h["p"].items():
        v[1].append(prices.get(pid))
    for pid, price in prices.items():
        if pid not in h["p"]:
            h["p"][pid] = [[None] * nw, [None] * nd + [price]]
    h["d"].append(day)
    while len(h["d"]) > DAYS:   # oldest daily point: keep it as a weekly one if a week has passed
        old = h["d"].pop(0)
        keep = not h["w"] or (datetime.date.fromisoformat(old) - datetime.date.fromisoformat(h["w"][-1])).days >= 7
        if keep:
            h["w"].append(old)
        for v in h["p"].values():
            x = v[1].pop(0)
            if keep:
                v[0].append(x)


def daily():
    day = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    for game, cur in today_lists().items():
        by = {}
        for pid, (gid, price) in cur.items():
            by.setdefault(gid, {})[pid] = price
        for gid, prices in by.items():
            h = load(game, gid)
            add_day(h, day, prices)
            save(game, gid, h)
        print(f"{game}: {len(by)} sets updated for {day}", flush=True)


def archive_day(day, work):
    """{ game: { groupId: { productId: price } } } from TCGCSV's archive for `day`, or None."""
    tool = shutil.which("7z") or shutil.which("7zz") or shutil.which("7za")
    arc = os.path.join(work, "a.7z")
    for n in range(6):
        r = subprocess.run(["curl", "-fsSL", "--max-time", "300", "-A", "card-binder-history (github.com/BilboSagggins/Card-Binder)",
                            "-o", arc, f"https://tcgcsv.com/archive/tcgplayer/prices-{day}.ppmd.7z"], capture_output=True, text=True)
        if r.returncode == 0:
            break
        if "429" in r.stderr and os.environ.get("HIST_PATIENT", "1") == "0":
            print(f"  {day}: busy (429), stopping for now", flush=True)
            return None
        if "429" in r.stderr:   # asked to slow down: wait longer each time
            print(f"  {day}: busy (429), waiting {60 * (n + 1)}s", flush=True)
            time.sleep(60 * (n + 1))
        else:
            time.sleep(5)
    else:
        print(f"  {day}: download failed ({r.stderr.strip()[-100:]})", flush=True)
        return None
    subprocess.run([tool, "x", "-y", f"-o{work}", arc] + [f"{day}/{c}/*" for c in GAMES.values()], check=False, capture_output=True)
    os.remove(arc)
    out = {}
    for game, cat in GAMES.items():
        g = out.setdefault(game, {})
        for path in glob.glob(os.path.join(work, day, str(cat), "*", "prices")):
            gid = os.path.basename(os.path.dirname(path))
            try:
                rows = json.load(open(path)).get("results") or []
            except Exception:
                continue
            by = {}
            for x in rows:
                by.setdefault(str(x["productId"]), []).append(x)
            g[gid] = {pid: pick(rs) for pid, rs in by.items()}
    shutil.rmtree(os.path.join(work, day), ignore_errors=True)
    return out


def backfill():
    today = datetime.datetime.now(datetime.timezone.utc).date()
    start_daily = today - datetime.timedelta(days=DAYS)
    days, d = [], FIRST
    while d < start_daily - datetime.timedelta(days=3):
        days.append(d); d += datetime.timedelta(days=7)
    days += [start_daily + datetime.timedelta(days=i) for i in range(DAYS)]
    # only products we still list (so names and sets are known)
    known = {g: {pid for pid in cur} for g, cur in today_lists().items()}
    hist = {}   # (game, gid) -> h
    work = tempfile.mkdtemp()
    for i, day in enumerate(days, 1):
        iso = day.isoformat()
        if i > 1:
            time.sleep(4)   # one archive at a time, gently
        data = archive_day(iso, work)
        if not data:
            continue
        weekly = day < start_daily
        for game, groups in data.items():
            for gid, prices in groups.items():
                prices = {k: v for k, v in prices.items() if k in known.get(game, ())}
                if not prices:
                    continue
                h = hist.setdefault((game, gid), {"w": [], "d": [], "p": {}})
                if weekly:
                    nw = len(h["w"])
                    for pid, v in h["p"].items():
                        v[0].append(prices.get(pid))
                    for pid, price in prices.items():
                        if pid not in h["p"]:
                            h["p"][pid] = [[None] * nw + [price], []]
                    h["w"].append(iso)
                else:
                    add_day(h, iso, prices)
        # sets that had no data that day still need the date, so their lists line up
        for h in hist.values():
            if weekly and (not h["w"] or h["w"][-1] != iso):
                h["w"].append(iso)
                for v in h["p"].values():
                    v[0].append(None)
            elif not weekly and (not h["d"] or h["d"][-1] != iso):
                add_day(h, iso, {})
        print(f"  {i}/{len(days)} {iso}: {sum(len(g) for g in data.values())} sets", flush=True)
    shutil.rmtree(work, ignore_errors=True)
    # trim leading empty weekly dates per set (sets released later)
    for (game, gid), h in hist.items():
        first = min((next((i for i, x in enumerate(v[0]) if x is not None), len(h["w"])) for v in h["p"].values()), default=0)
        if first:
            h["w"] = h["w"][first:]
            for v in h["p"].values():
                v[0] = v[0][first:]
        save(game, gid, h)
    print(f"backfill: {len(hist)} set files", flush=True)


def indexes():
    """Market indexes and each set's total card value over time, from the history files.
    sets: { game: { "d": [dates], "s": { groupId: [total per date, null before the set has prices] } } }"""
    out = {"updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "idx": {}, "sets": {}}
    for game in list(GAMES) + ["pokemon-zh"]:
        path = os.path.join(PRICES, f"{game}.json")
        if not os.path.exists(path):
            continue
        cards = json.load(open(path, encoding="utf-8"))["p"]
        series, per = {}, {}
        for fp in glob.glob(os.path.join(OUT, game, "*.json")):
            gid = os.path.basename(fp)[:-5]
            h = json.load(open(fp))
            ds = h["w"] + h["d"]
            tot = {}
            for pid, v in h["p"].items():
                ser = dict(zip(ds, v[0] + v[1]))
                series[pid] = ser
                if pid in cards:
                    for day, x in ser.items():
                        if x:
                            tot[day] = tot.get(day, 0) + x
            per[gid] = tot
        dates = sorted({d for t in per.values() for d in t})
        out["sets"][game] = {"d": dates, "s": {gid: [round(t[d]) if d in t else None for d in dates] for gid, t in per.items() if t}}
        if game != "pokemon":
            continue

        def basket(pids):
            vals, last = [], {}
            for day in dates:
                s, n = 0, 0
                for pid in pids:
                    x = series.get(pid, {}).get(day)
                    if x is None:   # carry the last known price so a missing day doesn't dent the index
                        x = last.get(pid)
                    else:
                        last[pid] = x
                    if x is not None:
                        s += x; n += 1
                vals.append(round(s) if n >= len(pids) * 0.8 else None)
            return vals
        sealed_path = os.path.join(PRICES, "pokemon-sealed.json")
        sj = json.load(open(sealed_path, encoding="utf-8"))
        sealed, released = sj["p"], {str(x[0]): x[2] for x in sj["sets"]}
        recent = (datetime.date.today() - datetime.timedelta(days=3 * 365)).isoformat()
        chase = sorted((pid for pid, e in cards.items() if e[0] and pid in series), key=lambda k: -cards[k][0])[:100]
        modern = sorted((pid for pid, e in sealed.items() if e[0] and pid in series and (released.get(str(e[2])) or "") >= recent),
                        key=lambda k: -sealed[k][0])[:100]
        out["idx"]["chase100"] = {"name": "Chase 100", "about": "The 100 most valuable English Pokémon cards today", "d": dates, "v": basket(chase), "pids": chase}
        out["idx"]["sealed100"] = {"name": "Modern sealed 100", "about": "The 100 most valuable sealed products from the last three years", "d": dates, "v": basket(modern), "pids": modern}
    with open(os.path.join(OUT, "index.json"), "w") as f:
        json.dump(out, f, separators=(",", ":"))
    print("index.json written", flush=True)


def fill(n):
    """Add up to n missing weekly points from the archive (oldest gaps first), a few a day, so a
    backfill that was cut short (or rate-limited) completes itself gently over the following days."""
    files = glob.glob(os.path.join(OUT, "*", "*.json"))
    have = set()
    for fp in files:
        if "/pokemon/" in fp.replace(os.sep, "/"):
            try:
                have.update(json.load(open(fp))["w"])
            except Exception:
                pass
    today = datetime.datetime.now(datetime.timezone.utc).date()
    want, d = [], FIRST
    while d < today:
        iso = d.isoformat()
        if not any(abs((datetime.date.fromisoformat(h) - d).days) <= 3 for h in have):
            want.append(iso)
        d += datetime.timedelta(days=7)
    print(f"fill: {len(want)} weekly points missing", flush=True)
    work = tempfile.mkdtemp()
    known = {g: set(cur) for g, cur in today_lists().items()}
    stop = time.time() + float(os.environ.get("HIST_DEADLINE", "1e9"))
    want.reverse()   # newest first: recent history matters most
    for i, iso in enumerate(want[:n]):
        if time.time() > stop:
            break
        if i:
            time.sleep(4)
        data = archive_day(iso, work)
        while not data and time.time() + 660 < stop:   # busy: rest ten minutes, then try again
            time.sleep(600)
            data = archive_day(iso, work)
        if not data:
            break   # busy or missing: try again tomorrow
        for game, groups in data.items():
            for gid, prices in groups.items():
                prices = {k: v for k, v in prices.items() if k in known.get(game, ())}
                if not prices:
                    continue
                h = load(game, gid)
                if iso in h["w"]:
                    continue
                at = sum(1 for x in h["w"] if x < iso)
                h["w"].insert(at, iso)
                for pid, v in h["p"].items():
                    v[0].insert(at, prices.get(pid))
                for pid, price in prices.items():
                    if pid not in h["p"]:
                        row = [None] * len(h["w"]); row[at] = price
                        h["p"][pid] = [row, [None] * len(h["d"])]
                save(game, gid, h)
        print(f"  filled {iso}", flush=True)
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    if "--backfill" in sys.argv:
        backfill()
    elif "--fill" in sys.argv:
        fill(int(os.environ.get("HIST_FILL", "200")))
    elif "--index" not in sys.argv:
        daily()
        if shutil.which("7z") or shutil.which("7zz") or shutil.which("7za"):
            # a few missing weeks a day, never holding up the price update: give up at the first "slow down"
            os.environ["HIST_PATIENT"] = "0"; os.environ.setdefault("HIST_DEADLINE", "300")
            fill(int(os.environ.get("HIST_FILL", "6")))
    indexes()
