import subprocess
sh = lambda c: print(subprocess.run(c, shell=True, capture_output=True, text=True).stdout[-3000:])
sh('pip install -q playwright pillow 2>&1 | tail -1; python3 -m playwright install --with-deps chromium >/dev/null 2>&1; echo ok')
sh('rm -rf site && git clone -q --depth 1 https://github.com/BilboSagggins/Card-Binder.git site && ls site/v2')
sh('rm -rf ui')
r = subprocess.run(['python3', 'scripts/ui_shots.py'], capture_output=True, text=True); print(r.stdout[-6000:]); print(r.stderr[-2500:])
# ui 1
