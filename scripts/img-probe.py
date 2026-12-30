import subprocess
sh = lambda c: print(subprocess.run(c, shell=True, capture_output=True, text=True).stdout[-3000:])
sh('pip install -q playwright pillow 2>&1 | tail -1; python3 -m playwright install --with-deps chromium >/dev/null 2>&1; echo ok')
sh('npm i -q --no-save @huggingface/transformers@3.5.1 --onnxruntime-node-install-cuda=skip 2>&1 | tail -2; echo npm done')
r = subprocess.run(['node', 'scripts/themes.mjs'], capture_output=True, text=True); print(r.stdout[-1500:]); print(r.stderr[-1500:])
# the live candidate (branch golive) on top of the live site, with the new themes file in place
sh('rm -rf site && git clone -q --depth 1 https://github.com/BilboSagggins/Card-Binder.git site && cd site && git fetch -q --depth 1 origin golive && git show FETCH_HEAD:index.html > index.html && cp ../out/themes.json emb/themes.json && grep -o "APP_VERSION = .[0-9.a-z-]*" index.html | head -1')
r = subprocess.run(['python3', 'scripts/ui_shots.py'], capture_output=True, text=True); print(r.stdout[-8000:]); print(r.stderr[-2500:])
# live check 1
