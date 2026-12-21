"""Durable per-user HUD preferences. Never persist display-size clamps."""
import json,os,tempfile
from pathlib import Path

def read(path):
    for source in (path,path.with_suffix('.bak')):
        try:
            obj=json.loads(source.read_text(encoding='utf-8-sig'))
            if isinstance(obj,dict):
                return obj
        except (OSError,ValueError):
            pass
    return {}

def atomic(path,body):
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix='sf-settings-',delete=False) as stream:
        tmp=Path(stream.name)
        try:
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
        except OSError:
            stream.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)

def write(path,values):
    body=json.dumps(values,indent=2,sort_keys=True).encode('utf8')
    try:
        old=path.read_bytes()
    except FileNotFoundError:
        old=None
    if old==body:
        return
    if old:
        try:
            if isinstance(json.loads(old),dict):
                atomic(path.with_suffix('.bak'),old)
        except ValueError:
            pass
    atomic(path,body)

def snapshot(cfg,recovery,original,temporary):
    data=cfg.copy()
    if recovery:
        # Preserve untouched layout groups while saving explicit edits.
        for group in (('x','y'),('keyx','keyy'),('scale',),('keyscale',),
                      ('showkeys',),('showstats',),('embed',)):
            if all(data.get(k)==temporary.get(k) for k in group) or not temporary:
                for k in group:
                    if k in original:
                        data[k]=original[k]
    return data


def visible_panels(cfg):
    """Keep custom positions and colors. Use floating Windows panels on subsequent starts."""
    cfg.update(dock_inputs=False,embed=False,medal=False,capture=False,borderless=True,showkeys=True,showstats=True)
