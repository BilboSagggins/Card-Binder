import json, os, urllib.request
tok = os.environ.get('CARDTRADER_TOKEN', '').strip()
print('token present:', bool(tok))
req = urllib.request.Request('https://api.cardtrader.com/api/v2/expansions', headers={'Authorization': 'Bearer ' + tok, 'User-Agent': 'card-binder-price-sync'})
exps = json.load(urllib.request.urlopen(req, timeout=90))
pk = [e for e in exps if e.get('game_id') == 5]
print('pokemon expansions', len(pk), 'highest id', max(e['id'] for e in pk))
for e in sorted(pk, key=lambda e: e['id']):
    if 'gem' in (e.get('name') or '').lower() or (e.get('code') or '').lower().startswith('cbb') or e['id'] > 4782:
        print(e['id'], repr(e.get('code')), e.get('name'))
