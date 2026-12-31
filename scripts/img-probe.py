import subprocess
sh = lambda c: print(subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout[-6000:], flush=True)
sh('command -v 7z || (sudo apt-get update -qq && sudo apt-get install -y -qq p7zip-full) >/dev/null 2>&1; command -v 7z')
sh('rm -rf site && git clone -q --depth 1 https://github.com/BilboSagggins/Card-Binder.git site && cd site && git fetch -q --depth 1 origin batch6 && git show FETCH_HEAD:scripts/build-history.py > scripts/build-history.py && (time python3 scripts/build-history.py --backfill) 2>&1 | tail -40; du -sh hist; ls hist/*/ | wc -l')
sh('rm -rf hist && cp -r site/hist hist && du -sh hist')
# hist 2
