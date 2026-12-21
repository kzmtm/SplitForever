"""Reversible borderless mode. No game file, monitor-mode or registry edits."""
from collections import deque
from dataclasses import dataclass

CAPTION=0x00C00000
POPUP=0x80000000
TRIM=0x00CF0000
EDGES=0x00020301

@dataclass
class Window:
    hwnd:int
    rect:tuple
    target:tuple
    style:int
    exstyle:int
    exclusive:bool=False
    maximized:bool=False

def border_style(flags):
    return (flags & ~TRIM) | POPUP

class Mode:
    def __init__(self,desktop):
        self.desktop=desktop
        self.original=None
        self.last=None
        self.since=0
        self.attempted=False
        self.pause=0
        self.history=deque()
        self.status='Waiting for TMUF'
        self.fail=False

    def restore(self):
        if self.original is not None:
            try:
                self.desktop.restore(self.original)
            except OSError:
                self.status='Could not restore the window'
                return False
        self.original=None
        self.history.clear()
        self.fail=False
        self.last=None
        self.status='Window control off'
        return True

    def tick(self,hwnd,enabled,now):
        if not enabled:
            if self.original or self.last or self.fail:
                self.restore()
            else:
                self.status='Window control off'
            return False
        if self.fail or now<self.pause:
            return False
        if not hwnd:
            self.last=None
            return False
        try:
            snap=self.desktop.inspect(hwnd)
            if not snap:
                self.last=None
                return False
            if self.original and self.original.hwnd!=hwnd:
                if self.desktop.owned(self.original.hwnd):
                    return False
                self.original=None
            if self.last!=snap:
                self.last=snap
                self.since=now
                return False
            full=snap.rect==snap.target
            if snap.exclusive and full:
                if self.attempted or self.original is not None:
                    self.status='Use Alt+Enter once to leave exclusive mode'
                elif now-self.since>=2 and self.desktop.toggle(hwnd):
                    self.attempted=True
                    self.status='Waiting for windowed mode'
                    self.pause=now+1.5
                    self.last=None
                return False
            if snap.exclusive:
                self.status='Waiting for windowed mode'
                return False
            if full and not (snap.style&CAPTION):
                self.status='Borderless active' if self.original else 'Monitor filled'
                return True
            if now-self.since<.75:
                return False
            if not self.original and not (snap.style & (CAPTION|0x40000)):
                self.status='Waiting for a framed window'
                return False
            while self.history and now-self.history[0]>12:
                self.history.popleft()
            if len(self.history)>=3:
                self.restore()
                self.fail=True
                self.status='Resize paused • toggle mode to retry'
                return False
            self.history.append(now)
            if not self.original:
                self.original=snap
            self.desktop.fill(snap)
            self.last=None
            self.status='Fitting window to monitor'
        except OSError:
            self.restore()
            self.fail=True
            self.status='Window resize failed • check permissions'
        return False
