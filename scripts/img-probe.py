import subprocess
sh = lambda c: print(subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout[-5000:], flush=True)
sh('command -v 7z || (sudo apt-get update -qq && sudo apt-get install -y -qq p7zip-full) >/dev/null 2>&1; command -v 7z')
sh('rm -rf site && git clone -q --depth 1 https://github.com/BilboSagggins/Card-Binder.git site && cd site && git fetch -q --depth 1 origin batch6 && git show FETCH_HEAD:scripts/build-history.py > scripts/build-history.py && git show FETCH_HEAD:scripts/build-prices.py > scripts/build-prices.py && cp -r ../hist hist && rm -f hist/var-*.json')
sh('[ -f hist/../../hist/var-pokemon.json ] || (cd site && (time env CARDTRADER_TOKEN= python3 scripts/build-prices.py) 2>&1 | grep -i "printing\\|real" | head; ls -la prices/*-var.json)')
sh('cd site && (time env HIST_PATIENT=0 HIST_DEADLINE=2400 python3 scripts/build-history.py --fill) 2>&1 | tail -25; du -sh hist')
sh('cp hist/var-*.json /tmp/ 2>/dev/null; rm -rf hist && cp -r site/hist hist && for g in pokemon pokemon-jp onepiece; do [ -f site/prices/$g-var.json ] && cp site/prices/$g-var.json hist/var-$g.json || cp /tmp/var-$g.json hist/ 2>/dev/null; done; du -sh hist; ls hist')
# hist 5
