"""Build the executable around the exact ZIP produced by tools/package.py."""
import hashlib, subprocess, sys, zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'dist'
sums=OUT/'SHA256SUMS.txt'
digest,name=sums.read_text().splitlines()[0].split()
archive=OUT/name
payload=archive.read_bytes()
assert hashlib.sha256(payload).hexdigest()==digest
exe=OUT/'SplitForeverSetup-Beta8.exe'
subprocess.run(['sh',HERE/'build.sh',exe],check=True)
code=(HERE/'bootstrap.py').read_text().replace('@DIGEST@',digest).replace('@NAME@',archive.stem)
with zipfile.ZipFile(exe,'a') as app:
    for entry,data in [('__main__.py',code),('windows.zip',payload)]:
        info=zipfile.ZipInfo(entry,date_time=(2026,12,21,0,0,0))
        app.writestr(info,data)
subprocess.run([sys.executable,'-I','-X','utf8',exe,'--verify'],check=True)
checksum=hashlib.sha256(exe.read_bytes()).hexdigest()
sums.write_text(f'{digest}  {name}\n{checksum}  {exe.name}\n')
print(exe,checksum)
