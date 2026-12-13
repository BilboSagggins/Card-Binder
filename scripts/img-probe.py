import subprocess
sh = lambda c: print(subprocess.run(c, shell=True, capture_output=True, text=True).stdout[-3000:])
sh('pip install -q playwright pillow 2>&1 | tail -1; python3 -m playwright install --with-deps chromium >/dev/null 2>&1; echo ok')
# the whole live site (prices, fingerprints) with the test copy's page on top
sh('rm -rf site && git clone -q --depth 1 https://github.com/BilboSagggins/Card-Binder.git site && cd site && git fetch -q --depth 1 origin welcome-screen && git show FETCH_HEAD:index.html > index.html && grep -c scLiveStart index.html')
r = subprocess.run(['python3', 'scripts/scan_e2e.py'], capture_output=True, text=True); print(r.stdout[-8000:]); print(r.stderr[-2500:])
# r 2
