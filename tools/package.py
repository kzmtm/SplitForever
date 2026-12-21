"""Make a repeatable installer from the tracked release files only."""
import hashlib, subprocess, sys, tempfile, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'app'))
from diagnostics import VERSION
from verify import EXPECTED
from setup_hud import MODULES
NAME='SplitForever-'+VERSION+'-beta.8-Windows'
OUT=ROOT/'dist'

def package():
    OUT.mkdir(exist_ok=True)
    files=['Setup.cmd','README.md','INSTALL.md','docs/maps.png','GUIDE.md','TESTING.md','CHANGELOG.md']
    files+=['app/'+p for p in MODULES+['SplitForever.dll','verify.py','wizard.py','setup_hud.py']]
    tests=subprocess.check_output(['git','ls-files','--','app/test_*.py'],cwd=ROOT,text=True).splitlines()
    if not tests or len(files)!=len(set(files)):
        raise SystemExit('Missing tests or duplicate package entries')
    files+=tests
    if hashlib.sha256((ROOT/'app/SplitForever.dll').read_bytes()).hexdigest()!=EXPECTED:
        raise SystemExit('Unexpected native DLL')
    out=OUT/(NAME+'.zip')
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(files):
            path=ROOT/name
            if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
                raise SystemExit('Unexpected file path')
            data=path.read_bytes()
            if name.endswith('.cmd'):
                data=data.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
            info=zipfile.ZipInfo(NAME+'/'+name,date_time=(2026,12,21,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            archive.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with tempfile.TemporaryDirectory(prefix='SplitForever beta ') as tmp:
        with zipfile.ZipFile(out) as archive:
            if archive.testzip() is not None:
                raise SystemExit('ZIP integrity check failed')
            archive.extractall(tmp)
        app=Path(tmp)/NAME/'app'
        subprocess.run([sys.executable,'-B','-m','unittest','-q'],cwd=app,check=True)
    checksum=hashlib.sha256(out.read_bytes()).hexdigest()
    (OUT/'SHA256SUMS.txt').write_bytes((checksum+'  '+out.name+'\n').encode('ascii'))
    print(out,checksum)

if __name__=='__main__':
    package()
