"""A single explicit queue request, bound to one online race and foreground game."""
import re,time
from diagnostics import trace
MAX_ID=650
MAX_PAGE=(MAX_ID+14)//15

def lookup_command(wanted):
    if not re.fullmatch(r'-?[0-9]{1,3}',wanted):
        raise ValueError('Invalid Kacky number')
    # Hunting and the row reader use ASCII minus. Only chat uses U+2013.
    return '/list #'+wanted.replace('-', '–')

def valid_chat(line):
    if re.fullmatch(r'/list #–?[0-9]{1,3}',line):
        return True
    row=re.fullmatch(r'/jukebox ([1-9][0-9]{0,2})',line)
    return bool(row and int(row[1])<=MAX_ID)

def command(row):
    if not isinstance(row,int) or not 1<=row<=MAX_ID:
        raise ValueError('Invalid list ID')
    return '/jukebox '+str(row)

def perform(h,request):
    import windowing as win
    import reader
    from PIL import ImageGrab
    wanted,epoch,auto,chosen=request
    trace.event('queue_request',number=int(wanted),auto=auto,confirmed=chosen)
    hwnd=h.host
    def check():
        if (win.key(27)&0x8000 or not h.f or not h.f.online or h.ledger.epoch!=epoch or h.host!=hwnd or
            win.foreground()!=hwnd or win.focused()!=h.game.pid or h.menu):
            raise ValueError('Canceled • focus or map changed')
    def capture():
        check()
        box=win.screen(hwnd)
        if not box or min(box[2:])<320:
            raise ValueError('No game window')
        x,y,w,ht=box
        img=ImageGrab.grab(bbox=(x,y,x+w,y+ht),all_screens=True)
        check()
        rows=reader.scan(img)
        trace.change('list_read',rows=rows,width=w,height=ht)
        return rows,box,img
    time.sleep(.33)
    check()
    if chosen is not None:
        rows,_,_=capture()
        if reader.find(rows,wanted)!=chosen or reader.page_number(rows)!=(chosen-1)//15+1:
            raise ValueError('List changed • queue canceled')
        check()
        win.chat(hwnd,h.game.pid,command(chosen))
        return chosen,True
    if capture()[0]:
        raise ValueError('Close the old /list panel and retry')
    win.chat(hwnd,h.game.pid,lookup_command(wanted))
    partial=False
    for page in range(1,MAX_PAGE+1):
        deadline=time.monotonic()+(5 if page==1 else 4)
        previous=None
        reads=0
        while time.monotonic()<deadline:
            time.sleep(.175)
            rows,box,image=capture()
            # A server may leave the old page visible for several frames.
            # Never click again until IDs prove the next page has arrived.
            if reader.page_number(rows)!=page:
                previous=None
                reads=0
                continue
            reads+=1
            arrow=page<MAX_PAGE and bool(reader.next_button(image))
            old=previous
            previous=(rows,box,arrow)
            if old is None or box!=old[1]:
                continue
            before=old[0]
            hits=[i for i,n in rows.items() if n==wanted]
            if len(hits)>1:
                raise ValueError(f'Duplicate #{wanted} on page {page} • check list')
            hit=reader.find(rows,wanted)
            if hit is not None and hit==reader.find(before,wanted) and 1<=hit<=MAX_ID:
                check()
                trace.event('list_stable',page=page,hit=hit,count=len(rows))
                if auto:
                    win.chat(hwnd,h.game.pid,command(hit))
                return hit,auto
            if hits or wanted in before.values():
                continue
            stable={i for i,n in rows.items() if before.get(i)==n}
            if not arrow or not old[2]:
                if not arrow and not old[2] and rows==before and (reads>=4 or page==MAX_PAGE):
                    if partial:
                        raise ValueError(f'#{wanted} unverified • some rows unreadable')
                    raise ValueError(f'No verified #{wanted} through page {page}')
                continue
            # Retry a partially recognized page before moving. Only the matched
            # row must agree in both frames to queue. Other rows may flicker.
            if len(stable)<15:
                if reads<4 or len(stable)<3:
                    continue
                partial=True
            check()
            trace.event('list_next',page=page,readable=len(stable))
            win.next_page(hwnd,h.game.pid,box)
            break
        else:
            raise ValueError(f'Could not verify page {page} • check /list')
    raise ValueError('No verified row through ID 650')

class QueueActions:
    def popup(self,text,delay=6):
        self.flash=self.notice=text
        self.until=time.monotonic()+delay

    def queue_map(self,row):
        if not row or self.juking:
            return
        n=row['n']
        line=lookup_command(n)
        if self.demo:
            self.notice='Demo only • '+line+' → match exact #'+n
            return
        if not self.checks['send'].get():
            self.root.clipboard_clear()
            self.root.clipboard_append(line)
            self.notice='Copied '+line+' • enable chat in Settings to send'
            return
        if not self.host or not self.f or not self.f.online:
            self.notice='Join an online race first.'
            return
        if time.monotonic()<getattr(self,'next_request',0):
            self.notice='Wait a moment before another request.'
            return
        self.apply()
        if self.menu:
            return
        self.next_request=time.monotonic()+4
        self.verify_request=None
        self.start_job((n,self.ledger.epoch,self.cfg['autoqueue'],None))

    def start_job(self,request):
        if getattr(self,'map_window',None):
            import windowing as win
            self.map_window.withdraw()
            win.setfront(self.host)
        self.juking=True
        self.keys_panel.hide()
        self.root.attributes('-alpha',0.0)
        self.job('queue',request,lambda r:perform(self,r))

    def queue_result(self,request,result,error):
        self.juking=False
        self.root.attributes('-alpha',.94 if self.cfg['showstats'] or self.cfg['media'] or self.dock_scale else 0.0)
        self.verify_request=None
        if error:
            self.popup(error)
            return
        n,epoch,_,_=request
        row,sent=result
        trace.event('queue_result',row=row,sent=sent)
        if sent:
            self.popup(f'Sent /jukebox {row} for #{n}')
        else:
            self.popup(f'#{n}  •  Page {(row-1)//15+1}  •  ID {row}  •  F8 send / Esc',10)
            self.verify_request=(n,epoch,False,row)
            self.f8held=True

    def confirm_queue(self,now):
        if not self.verify_request:
            return
        from telemetry import key,focused
        if (now>self.until or self.menu or self.ledger.epoch!=self.verify_request[1]
            or focused()!=self.game.pid or key(27)&0x8000):
            self.verify_request=None
            trace.event('queue_cancel')
            self.popup('Queue canceled',2)
            return
        pressed=bool(key(0x77)&0x8000)
        if pressed and not self.f8held:
            req=self.verify_request
            self.verify_request=None
            self.start_job(req)
        self.f8held=pressed
