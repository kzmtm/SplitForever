"""Entry point for the Windows installer archive."""
import hashlib
import io
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

def main():
    with zipfile.ZipFile(sys.argv[0]) as package:
        payload=package.read('windows.zip')
    if hashlib.sha256(payload).hexdigest()!='@DIGEST@':
        raise ValueError('Damaged Windows package')
    with tempfile.TemporaryDirectory(prefix='SplitForever setup ') as folder:
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            archive.extractall(folder)
        app=Path(folder)/'@NAME@'/'app'
        import tkinter, venv
        if sys.argv[1:]==['--verify']:
            return subprocess.call([sys.executable,'-E','-s','-B','-m','unittest','-q'],cwd=app)
        if sys.platform!='win32' or sys.maxsize<=2**32:
            raise RuntimeError('Requires Windows with 64-bit Python')
        return subprocess.call([sys.executable,'-E','-s','-X','utf8','wizard.py'],cwd=app)

if __name__=='__main__':
    sys.exit(main())
