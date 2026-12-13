import subprocess
sh = lambda c: print(subprocess.run(c, shell=True, capture_output=True, text=True).stdout[-3000:])
sh('pip install -q playwright pillow 2>&1 | tail -1; python3 -m playwright install --with-deps chromium >/dev/null 2>&1; echo ok')
sh('rm -rf site && git clone -q --depth 1 https://github.com/BilboSagggins/Card-Binder.git site && cd site && git fetch -q --depth 1 origin welcome-screen && git show FETCH_HEAD:index.html > index.html')
for name, mode in [('dump-sample.json', 'sample'), ('dump-live.json', 'live')]:
    r = subprocess.run(['python3', 'scripts/live_e2e.py', name, mode], capture_output=True, text=True); print('=====', mode); print(r.stdout[-4000:]); print(r.stderr[-1500:])
# r 6
