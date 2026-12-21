"""Local install and a short-lived, loopback-only TMLoader product feed."""
import os,sys,shutil,json,hashlib,io,zipfile,venv,re,subprocess,threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from http.client import HTTPConnection

from diagnostics import trace,VERSION
SRC=Path(__file__).resolve().parent
URL='http://127.0.0.1:48763/'
MODULES=['menu_copy.py','cloud_sync.py','preferences.py','palette.py','input_window.py','capture_panel.py','input_panel.py','kacky_wheel.py','nowplaying.py','diagnostics.py','overlay.py','telemetry.py','core.py','services.py','club.py','windowing.py','display_mode.py','reader.py','digits.json','browser_panel.py','menu.py','jukebox.py']

def resources(legacy=False):
    # Both entries use the same verified bootstrap. Serve only one at a time.
    number='0.1.1' if legacy else VERSION
    name='SplitForever-'+number+'.zip'
    dll=(SRC/'SplitForever.dll').read_bytes()
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w') as z:
        entry=zipfile.ZipInfo('SplitForever.dll')
        entry.create_system=3  # Match the original feed on Windows and Linux.
        z.writestr(entry,dll)
    payload=stream.getvalue()
    version=dict(executable='SplitForever.dll',download_link=URL+name,
                 hash_sha256=hashlib.sha256(payload).hexdigest(),changelog='Added ordinal 1 and Windows load check' if legacy else 'SplitForever 0.5.0 Beta 8 launcher')
    product=dict(name='SplitForever',author='SplitForever',type='modification',
                 description='Per-map practice dashboard for TM Forever',homepage='',versions={number:version})
    feed=dict(api=1,game='TmForever',products={'SplitForever':product})
    return {'/index.json':json.dumps(feed).encode(),'/'+name:payload}

def without_feed(text):
    # Only touch exact server entries, never comments or other configuration keys.
    active=None
    kept=[]
    for line in text.splitlines(keepends=True):
        # Only remove the exact leading entry inserted into a flow sequence.
        flow=re.fullmatch(r"( *servers: *\[ *)(.*?)( *\] *(?:#.*)?)(\r?\n)?",line)
        if flow:
            first,sep,other=flow[2].partition(',')
            if first.strip().strip("'"+chr(34))==URL:
                line=flow[1]+other.lstrip()+flow[3]+(flow[4] or '')
            active=None
        header=re.fullmatch(r'([ \t]*)servers:\s*(?:#.*)?',line)
        if header:
            active=len(header[1])
        elif active is not None and line.strip() and not line.lstrip().startswith('#'):
            item=re.fullmatch(r"""([ \t]*)-\s+(['"]?)([^'"\s]+)\2\s*(?:#.*)?""",line)
            depth=len(line)-len(line.lstrip())
            if depth<active or (depth==active and not item):
                active=None
            elif item and item[3]==URL:
                continue
        kept.append(line)
    return ''.join(kept)

def configure(text):
    if without_feed(text)!=text:
        return text
    for line in text.splitlines():
        match=re.fullmatch(r'\s*servers:\s*\[(.*)\]\s*(?:#.*)?',line)
        if match and URL in [v.strip().strip("'"+chr(34)) for v in match[1].split(',')]:
            return text
    lines=text.splitlines(keepends=True)
    for i,line in enumerate(lines):
        m=re.fullmatch(r'([ \t]*)servers:\s*(.*?)\s*',line)
        if not m:
            continue
        lead,rest=m.groups()
        inline=re.fullmatch(r"( *servers: *\[ *)(.*?)( *\] *(?:#.*)?)(\r?\n)?",line)
        if inline:
            lines[i]=inline[1]+"'"+URL+"'"+(", " if inline[2] else "")+inline[2]+inline[3]+(inline[4] or '')
            return ''.join(lines)
        if rest and rest!='[]' and not rest.startswith('#'):
            raise ValueError('Unsupported servers format. Add '+URL+' to servers manually.')
        indent=lead+'  '
        for after in lines[i+1:]:
            if after.strip() and not after.lstrip().startswith('#'):
                entry=re.match(r'^(\s*)-\s',after)
                if entry:
                    indent=entry.group(1)
                break
        nl='\r\n' if line.endswith('\r\n') else '\n'
        lines[i]=lead+'servers:'+(' '+rest if rest.startswith('#') else '')+nl+indent+"- '"+URL+"'"+nl
        return ''.join(lines)
    return text.rstrip()+"\nservers:\n  - '"+URL+"'\n"

def prioritize(text):
    """Move our existing block entry first without rewriting unrelated YAML."""
    lines=text.splitlines(keepends=True)
    first=None
    for i,line in enumerate(lines):
        if re.fullmatch(r' *servers: *(?:#.*)?',line.rstrip('\r\n')):
            first=i+1
            continue
        if first is None or not line.strip() or line.lstrip().startswith('#'):
            continue
        if not re.match(r'^ *- +',line):
            first=None
            continue
        if without_feed('servers:\n'+line)=='servers:\n':
            if i==first:
                return text
            # Preserve the final newline even if the last entry had none.
            if not line.endswith('\n'):
                lines[i]=line+('\r\n' if '\r\n' in text else '\n')
            lines.insert(first,lines.pop(i))
            return ''.join(lines)
    return text

def restore_order(before,staged,current):
    # Restore only the changed region. Leave concurrent edits untouched.
    old=before.splitlines(keepends=True)
    new=staged.splitlines(keepends=True)
    if len(old)!=len(new):
        return current
    changed=[i for i,(a,b) in enumerate(zip(old,new)) if a!=b]
    if not changed:
        return current
    start,end=changed[0],changed[-1]+1
    while start and not re.match(r"^ *servers:",new[start]):
        start-=1
    block=''.join(new[start:end])
    if current.count(block)==1:
        return current.replace(block,''.join(old[start:end]),1)
    return current

def handler(files):
    class Feed(BaseHTTPRequestHandler):
        def do_HEAD(self):
            self.do_GET(True)
        def do_GET(self,head=False):
            path=self.path.removeprefix(URL).split('?')[0]
            path='/'+path.lstrip('/')
            if path=='/':
                path='/index.json'
            if path not in files:
                trace.event('feed_unknown_path')
                print('Local request received for an unknown file. Check the loader log.',flush=True)
                self.send_error(404)
                return
            probe=self.headers.get('X-SplitForever-Probe')=='1'
            if not probe:
                trace.event('feed_request',index=path=='/index.json',head=head)
            body=files[path]
            self.send_response(200)
            self.send_header('Content-Type','application/json' if path.endswith('.json') else 'application/zip')
            self.send_header('Cache-Control','no-store, max-age=0')
            self.send_header('Content-Length',str(len(body)))
            self.end_headers()
            if head and not probe:
                print('Local server received a HEAD request. Waiting for download.',flush=True)
            if not head:
                self.wfile.write(body)
                self.wfile.flush()
                if probe: return
                print('SF_INDEX_SENT' if path=='/index.json' else 'SF_PACKAGE_SENT '+path[1:],flush=True)
    return Feed

def probe_feed(address,legacy):
    # Use a real HTTP round trip without counting it as a TMLoader request.
    def fetch(path):
        conn=HTTPConnection(*address,timeout=4)
        try:
            conn.request('GET',path,headers={'X-SplitForever-Probe':'1'})
            response=conn.getresponse()
            if response.status!=200:
                raise RuntimeError('Local loader check failed: '+str(response.status))
            return response.read()
        finally:
            conn.close()
    expected=resources(legacy)
    if fetch('/index.json')!=expected['/index.json']:
        raise RuntimeError('Unexpected local catalog')
    for key in expected:
        if key.endswith('.zip') and fetch(key)!=expected[key]:
            raise RuntimeError('Unexpected local launcher ZIP')
    print('Self-check passed: local index and launcher ZIP match. Waiting for TMLoader.')

def check_runtime(home):
    # Test the interpreter the DLL launches. A working console Python alone
    # does not establish that the windowed interpreter and Tk can start.
    scripts=home/'runtime/Scripts'
    probe=("import tkinter as tk,telemetry,overlay,services,diagnostics; "
           "assert diagnostics.VERSION=="+repr(VERSION)+"; "
           "root=tk.Tk(); root.withdraw(); root.update_idletasks(); root.destroy()")
    for name in ('python.exe','pythonw.exe'):
        proc=subprocess.run([scripts/name,'-E','-s','-c',probe],cwd=home,
                            capture_output=True,timeout=25)
        if proc.returncode:
            print(proc.stderr.decode(errors='replace')[-1400:])
            raise RuntimeError(name+' could not initialize the installed HUD and Tk.')
    print('HUD startup check passed with python.exe and pythonw.exe.')

def install():
    import tkinter
    if os.name!='nt' or sys.version_info<(3,10):
        sys.exit('Use Windows with Python 3.10+ and Tk.')
    if '--extras' in sys.argv or '--media' in sys.argv:
        home=Path(os.environ['LOCALAPPDATA'])/'SplitForever'
        home.mkdir(exist_ok=True)
        python=home/'runtime/Scripts/python.exe'
        probe=('from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager'
               if '--media' in sys.argv else 'import numpy,PIL,playwright.sync_api')
        if python.exists() and subprocess.run([python,'-c',probe],stderr=subprocess.DEVNULL).returncode==0:
            print('Already installed. Import check passed.')
            return
        venv.EnvBuilder(with_pip=True).create(home/'runtime')
        if '--media' in sys.argv:
            packages=['winrt-'+part+'>=3,<4' for part in ('runtime','Windows.Media.Control',
                'Windows.Media','Windows.Foundation','Windows.Foundation.Collections','Windows.Storage.Streams')]
            subprocess.run([python,'-m','pip','install','--only-binary=:all:',*packages],check=True)
            subprocess.run([python,'-c','from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager'],check=True)
            print('Media support installed. Launch the updated HUD and open F3 > Music.')
            return
        subprocess.run([python,'-m','pip','install','--only-binary=:all:','numpy>=1.24,<3','Pillow>=10','playwright>=1.45,<2'],check=True)
        subprocess.run([python,'-c','import numpy,PIL,playwright.sync_api'],check=True)
        print('Map and jukebox packages installed.')
        return
    if '--direct' not in sys.argv and '--core' not in sys.argv:
        from verify import verify
        print('Checking 0.5.0 with 32-bit Windows PowerShell before modifying any settings...')
        trace.event('dll_check')
        verify()
        trace.event('dll_pass')
    home=Path(os.environ['LOCALAPPDATA'])/'SplitForever'
    home.mkdir(exist_ok=True)
    trace.event('runtime_setup')
    print('Installing HUD under',home)
    venv.EnvBuilder(with_pip=False).create(home/'runtime')
    for name in MODULES:
        shutil.copyfile(SRC/name,home/name)
    python=home/'runtime/Scripts/python.exe'
    check_runtime(home)
    if '--restore-panels' in sys.argv:
        import preferences
        settings=home/'settings.json'
        data=preferences.read(settings)
        if not data and settings.exists() and settings.read_text(encoding='utf-8-sig').strip()!='{}':
            sys.exit('Settings could not be read. No preferences overwritten.')
        preferences.visible_panels(data)
        preferences.write(settings,data)
        print('Both overlays enabled in floating mode. Saved layout and statistics kept.')
    trace.event('runtime_ready')
    print('Installed SplitForever HUD '+VERSION+'. Check the F3 header in game.')
    if '--core' in sys.argv:
        print('HUD installed and checked.')
        return
    if '--direct' in sys.argv:
        # For a pre-running client, launch the same UI without the loader bootstrap.
        import csv
        rows=csv.reader(subprocess.check_output(['tasklist.exe','/FI','IMAGENAME eq TmForever.exe','/FO','CSV','/NH']).decode(errors='replace').splitlines())
        pids=[r[1] for r in rows if len(r)>1 and r[0].lower()=='tmforever.exe']
        trace.event('game_processes',count=len(pids))
        if len(pids)!=1:
            sys.exit('Start exactly one TMForever client, then try again.')
        flags=[flag for flag in ('--floating','--recover') if flag in sys.argv]
        print('HUD starting. Switch back to TMUF. Press Ctrl+F10 to bring the HUD back.')
        proc=subprocess.run([python,'-E','-s',home/'overlay.py',pids[0],*flags],cwd=home)
        if proc.returncode==23:
            sys.exit('A HUD is already running. Close TMUF and reopen it with SplitForever unchecked, then retry.')
        proc.check_returncode()
        return
    cfg=home.parent/'TMLoader/config.yaml'
    if '--config' in sys.argv:
        cfg=Path(sys.argv[sys.argv.index('--config')+1])
    elif not cfg.is_file():
        cfg=Path(input('Enter full path to TMLoader config.yaml: ').strip('" '))
    if cfg.name.lower()!='config.yaml' or not cfg.is_file():
        sys.exit('Run the installed TMLoader once, close it, then retry.')
    try:
        http=ThreadingHTTPServer(('127.0.0.1',48763),handler(resources('--legacy' in sys.argv)))
    except OSError as exc:
        if getattr(exc,'winerror',None)==10048 or exc.errno in (98,10048):
            sys.exit('Port 48763 is in use. Close the other SplitForever wizard before relaunching.')
        raise
    with http:
        feed_session(cfg,http,wizard="--config" in sys.argv)

def feed_session(cfg,http,wizard=False):
    old=cfg.read_bytes()
    raw=old.decode('utf-8-sig')
    configured=configure(raw)
    new=prioritize(configured)
    moved=new!=configured
    temporary=new!=raw
    if temporary:
        print('Temporarily placing the local server first in',cfg)
        if not wizard and input('Continue? [y/N] ').strip().lower()!='y':
            return
        backup=cfg.with_name('config.before-SplitForever.yaml')
        if not backup.exists():
            backup.write_bytes(old)
    else:
        print('Reusing the existing SplitForever server entry. No config edit needed.')
    def replace(data,expected):
        if cfg.read_bytes()!=expected:
            sys.exit('Config changed during setup. No settings overwritten.')
        tmp=cfg.with_name('config.splitforever.tmp')
        tmp.write_bytes(data)
        tmp.replace(cfg)
    bom=b'\xef\xbb\xbf' if old.startswith(b'\xef\xbb\xbf') else b''
    staged=bom+new.encode('utf8')
    if temporary:
        replace(staged,old)
    worker=threading.Thread(target=http.serve_forever,daemon=True)
    try:
        worker.start()
        trace.event('feed_ready',temporary=temporary)
        legacy='--legacy' in sys.argv
        if isinstance(http,ThreadingHTTPServer):
            probe_feed(http.server_address,legacy)
        print('Config:',cfg)
        print('Offering SplitForever launcher', '0.1.1' if legacy else VERSION)
        print('Open TMLoader. Select SplitForever, then Play. Keep this window open.')
        if wizard:
            print('SF_FEED_READY',flush=True)
            sys.stdin.readline()
            return
        input('After closing the game AND TMLoader press Enter to stop the local feed. ')
    finally:
        if worker.is_alive():
            http.shutdown()
            worker.join()
        if temporary:
            current=cfg.read_bytes()
            if current==staged:
                replace(old,current)
            else:
                text=current.decode('utf-8-sig')
                cleaned=restore_order(raw,new,text) if moved else without_feed(text)
                if cleaned!=text:
                    replace((b'\xef\xbb\xbf' if current.startswith(b'\xef\xbb\xbf') else b'')+cleaned.encode('utf8'),current)
                elif URL in text:
                    print('The server format changed. Existing settings left intact.')

if __name__=='__main__':
    trace.begin('direct' if '--direct' in sys.argv else 'extras' if '--extras' in sys.argv or '--media' in sys.argv else 'setup')
    trace.hooks()
    try:
        install()
    except SystemExit as exc:
        trace.error('setup_exit',exc)
        raise
    else:
        trace.stop()
