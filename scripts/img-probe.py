import subprocess
sh = lambda c: print(subprocess.run(c, shell=True, capture_output=True, text=True).stdout[-3000:])
sh('pip install -q playwright pillow 2>&1 | tail -1; python3 -m playwright install --with-deps chromium >/dev/null 2>&1; echo ok')
sh('rm -rf site && git clone -q --depth 1 https://github.com/BilboSagggins/Card-Binder.git site && cd site && git fetch -q --depth 1 origin features && git show FETCH_HEAD:index.html > index.html && grep -o "APP_VERSION = .[0-9.a-z-]*" index.html | head -1')
r = subprocess.run(['python3', 'scripts/ui_shots.py'], capture_output=True, text=True); print(r.stdout[-9000:]); print(r.stderr[-2500:])
# features 4
