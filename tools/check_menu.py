"""Interactive Tk regression test. Run with a display from a source checkout."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
sys.argv.append('--demo')
import overlay,tkinter as tk
from menu_copy import Replica

r=tk.Tk()
r.tk.call('tk','scaling',96/72)
errors=[]
r.report_callback_exception=lambda *exc:errors.append(exc)
h=overlay.Dashboard(r)
def settle(ms=35):
    r.update()
    r.after(ms,r.quit)
    r.mainloop()
    r.update()
    if errors: raise errors[0][1]
def children(w):
    for child in w.winfo_children():
        yield child
        yield from children(child)
def btn(name,w=None):
    return next(b for b in children(w or h.menu) if isinstance(b,tk.Button) and b['text']==name)
h.toggle()
settle()
m=h.menu
assert m.current_page is None
mirror=tk.Toplevel(r)
mirror.withdraw()
replica=Replica(tk.Canvas(mirror))
replica.present(m)
assert replica.widgets[btn('Settings')].cget('text')=='Settings'
original=overlay.menu.bounds
for width in (480,640,720,920,1280):
    overlay.menu.bounds=lambda h,w:(0,0,width,480)
    m.select_page(None)
    settle()
    for b in btn('Settings').master.buttons:
        assert b.winfo_ismapped() and b.winfo_width()>=b.winfo_reqwidth()
        assert b.winfo_rooty()+b.winfo_height()<=m.winfo_rooty()+m.winfo_height(),(width,b['text'])
overlay.menu.bounds=original
m.select_page(None)
settle()
btn('Settings').event_generate('<Enter>')
settle(240)
assert m.current_page is False
btn('Settings').event_generate('<Leave>')
m.event_generate('<Leave>')
settle(320)
assert m.current_page is None
for title in ['Settings','Layout & inputs','Colors','Kacky maps','Wheel','Music','Capture','Cloud']:
    b=btn(title)
    b.event_generate('<Enter>')
    settle(240)
    print(title,m.current_page,m.geometry(),m.pinned)
    assert m.current_page is not None and not m.pinned
    b.event_generate('<Leave>')
    b.invoke()
    assert m.pinned
    replica.present(m)
    assert replica.widgets[b].cget('background')==b.cget('background')
    if title=='Settings':
        source=h.inputs['pid']
        assert source.get()=='0' and replica.widgets[source].get()=='•'
        assert not replica.widgets[btn('Load stats')].cget('command')
    if title=='Kacky maps':
        assert replica.widgets[h.maps.list].find_all()
    if title=='Capture':
        assert h.checks['record_menu'].get()
    b.invoke()
    settle()
    assert m.current_page is None
btn('Kacky maps').invoke()
settle()
h.maps.query.set('200')
h.maps.show('200')
btn('↗  Eject maps').invoke()
settle()
assert h.map_window and h.maps.uid=='200'
h.toggle()
settle()
assert h.menu is None and h.map_window and h.maps.query.get()=='200'
btn('Dock in F3',h.map_window).invoke()
settle()
assert not h.map_window and h.onmaps and h.maps.query.get()=='200' and h.maps.uid=='200'
btn('Window').invoke()
settle()
replica.present(h.menu)
assert replica.widgets[btn('Top bar')].cget('text')=='Top bar'
mirror.destroy()
h.toggle()
h.toggle()
settle()
assert not h.menu.top_mode
btn('Top bar').invoke()
settle()
assert h.menu.current_page is None and h.menu.top_mode
h.quit()
print('Passed')
