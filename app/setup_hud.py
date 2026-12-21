"""Local install and a short-lived, loopback-only TMLoader product feed."""
import os,sys,shutil,json,hashlib,io,zipfile,venv,re,subprocess,threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler,HTTPServer

from diagnostics import trace,VERSION
SRC=Path(__file__).resolve().parent
URL='http://127.0.0.1:48763/'
MODULES=['preferences.py','palette.py','input_window.py','capture_panel.py','input_panel.py','kacky_wheel.py','nowplaying.py','diagnostics.py','overlay.py','telemetry.py','core.py','services.py','club.py','windowing.py','display_mode.py','reader.py','digits.json','browser_panel.py','menu.py','jukebox.py']

# TMLoader installs only the launcher. The HUD is shared across these releases.
RELEASES={
    VERSION:'Private beta 1 - dashboard, Kacky browser, wheel, media and capture testing',
    '0.2.24':'All Kacky maps, multi-sort and F3 capture recovery',
    '0.2.23':'Jukebox paging and exact signed map matching',
    '0.2.22':'Signed Kacky list searches with # and en dash',
    '0.2.21':'Keep Medal HUD visible during F3',
    '0.2.20':'Stable Medal capture updates',
    '0.2.19':'Capture visibility fix and Kacky filters',
    '0.2.18':'Compact playtime and music HUD',
    '0.2.17':'Automatic online Kacky map linking',
    '0.2.16':'Restore visible panels from F3 and stable startup',
    '0.2.15':'Persistent HUD layout and live Medal attachment',
    '0.2.14':'HUD colors and Medal window capture preset',
    '0.2.13':'Keyboard steering fallback and optional stick display',
    '0.2.12':'Independent input panel and pedal fallback',
    '0.2.11':'Desktop capture preset and clip test',
    '0.2.10':'HUD visibility recovery and Windows launch checks',
    '0.2.9':'Separate F3 window and stable menu updates',
    '0.2.8':'Release catalog, feed status and F3 HUD version',
    '0.2.7':'Four-key input display with proportional steering',
    '0.2.6':'Unfinished Kacky map wheel',
    '0.2.5':'Unified setup wizard',
    '0.2.4':'Optional Windows music and video controls',
    '0.2.3':'Local diagnostic log and export',
    '0.2.2':'Automatic borderless fullscreen and restore',
    '0.2.1':'Reuse existing local feed on relaunch',
    '0.2.0':'Embedded HUD, inputs, Kacky and jukebox',
    '0.1.1':'Added ordinal 1 and Windows load check',
}

def resources():
    dll=(SRC/'SplitForever.dll').read_bytes()
    files={}
    versions={}
    for number,notes in RELEASES.items():
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as z:
            z.writestr(zipfile.ZipInfo('SplitForever.dll'),dll)
            # Preserve the original 0.1.1 archive. New packages carry release
            # metadata without adding any files to the game directory.
            if number!='0.1.1':
                z.comment=('SplitForever '+number+' | '+notes).encode('utf8')
        name='SplitForever-'+number+'.zip'
        files['/'+name]=payload=stream.getvalue()
        versions[number]=dict(executable='SplitForever.dll',download_link=URL+name,
            hash_sha256=hashlib.sha256(payload).hexdigest(),changelog=notes)
    product=dict(name='SplitForever',author='SplitForever',type='modification',
                 description='Shared HUD launcher. Check F3 for the running HUD version.',
                 homepage='',versions=versions)
    feed=dict(api=1,game='TmForever',products={'SplitForever':product})
    files['/index.json']=json.dumps(feed).encode()
    return files

def without_feed(text):
    # Only touch exact server entries, never comments or other configuration keys.
    active=None
    kept=[]
    for line in text.splitlines(keepends=True):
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

def handler(files):
    class Feed(BaseHTTPRequestHandler):
        def do_HEAD(self):
            self.do_GET(True)
        def do_GET(self,head=False):
            path='/'+self.path.split('?')[0].lstrip('/')
            if path=='/':
                path='/index.json'
            if path not in files:
                self.send_error(404)
                return
            trace.event('feed_request',index=path=='/index.json')
            body=files[path]
            self.send_response(200)
            self.send_header('Content-Type','application/json' if path.endswith('.json') else 'application/zip')
            self.send_header('Cache-Control','no-store, max-age=0')
            self.send_header('Content-Length',str(len(body)))
            self.end_headers()
            if not head:
                self.wfile.write(body)
                self.wfile.flush()
                print('SF_INDEX_SENT' if path=='/index.json' else 'SF_PACKAGE_SENT '+path[1:],flush=True)
    return Feed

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
        http=HTTPServer(('127.0.0.1',48763),handler(resources()))
    except OSError as exc:
        if getattr(exc,'winerror',None)==10048 or exc.errno in (98,10048):
            sys.exit('Port 48763 is in use. Close the other SplitForever wizard before relaunching.')
        raise
    with http:
        feed_session(cfg,http,wizard="--config" in sys.argv)

def feed_session(cfg,http,wizard=False):
    old=cfg.read_bytes()
    raw=old.decode('utf-8-sig')
    new=configure(raw)
    temporary=new!=raw
    if temporary:
        print('Close TMLoader. This temporarily adds',URL,'to',cfg)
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
        print('Offering launcher releases '+', '.join(RELEASES))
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
                cleaned=without_feed(text)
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
