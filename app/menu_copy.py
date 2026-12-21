"""A read-only Tk replica of the visible F3 controls. Never sample the desktop."""
import tkinter as tk

# Only visual options. In particular don't share commands, variables or menus.
STYLE=set('background foreground highlightthickness highlightbackground font anchor justify '
          'padx pady relief borderwidth wraplength activebackground activeforeground '
          'disabledforeground selectcolor indicatoron orient length from to resolution '
          'troughcolor label showvalue sliderlength compound'.split())
DYNAMIC={'background','foreground','text','state','image','font','relief'}
ITEMS={
    'rectangle':'fill outline width', 'oval':'fill outline width',
    'arc':'fill outline width start extent style',
    'text':'fill font anchor text angle width justify',
    'line':'fill width', 'polygon':'fill outline width'
}

class Replica:
    def __init__(self,target):
        self.target=target
        self.widgets={}

    def present(self,source):
        seen=set()
        self._children(source,self.target,seen)
        for widget in self.widgets.keys()-seen:
            copy=self.widgets.pop(widget)
            if copy.winfo_exists():
                copy.destroy()

    def _children(self,parent,target,seen):
        for src in parent.winfo_children():
            if isinstance(src,(tk.Menu,tk.Toplevel)) or not src.winfo_ismapped():
                continue
            cls=type(src)
            if cls not in (tk.Frame,tk.Label,tk.Button,tk.Checkbutton,tk.Radiobutton,
                            tk.Entry,tk.Menubutton,tk.Canvas,tk.Scrollbar,tk.Scale):
                continue
            seen.add(src)
            dst=self.widgets.get(src)
            if dst is None:
                keys=set(src.keys())
                style={k:src.cget(k) for k in STYLE & keys}
                if cls in (tk.Checkbutton,tk.Radiobutton):
                    # Tk's default radio variable is global. Isolate each replica.
                    style.update(variable=tk.IntVar(target,value=0))
                    if cls is tk.Radiobutton:
                        style.update(value=1)
                dst=cls(target,takefocus=False,**style)
                dst._selection=style.get('variable')
                dst.bindtags(())
                dst._options_to_copy=DYNAMIC & keys
                dst._previous={}
                dst._box=None
                dst._drawing=None
                self.widgets[src]=dst
            box=(src.winfo_x(),src.winfo_y(),src.winfo_width(),src.winfo_height())
            if box!=dst._box:
                dst.place(x=box[0],y=box[1],width=box[2],height=box[3],bordermode='outside')
                dst._box=box
            values={k:src.cget(k) for k in dst._options_to_copy}
            if getattr(src,'private_capture',False) and 'text' in values:
                values['text']='[hidden in recording]'
            delta={k:v for k,v in values.items() if dst._previous.get(k)!=v}
            if delta:
                dst.configure(**delta)
                dst._previous=values
            if cls is tk.Entry:
                value=src.get()
                if getattr(src,'private_capture',False):
                    value='•'*min(len(value),8)
                if dst.get()!=value:
                    dst.delete(0,'end')
                    dst.insert(0,value)
            elif cls in (tk.Checkbutton,tk.Radiobutton):
                key='onvalue' if cls is tk.Checkbutton else 'value'
                selected=str(src.getvar(src.cget('variable')))==str(src.cget(key))
                if dst._selection.get()!=selected:
                    dst._selection.set(selected)
            elif cls is tk.Scale:
                if dst.get()!=src.get():
                    dst.set(src.get())
            elif cls is tk.Scrollbar:
                dst.set(*src.get())
            elif cls is tk.Canvas:
                self._draw(src,dst)
            self._children(src,dst,seen)

    @staticmethod
    def _draw(src,dst):
        # Limit work to visible rows even on a full Kacky catalogue.
        x,y=src.canvasx(0),src.canvasy(0)
        visible=src.find_overlapping(x,y,x+src.winfo_width(),y+src.winfo_height())
        drawing=[]
        for item in visible:
            kind=src.type(item)
            if kind not in ITEMS:  # canvas windows are handled by _children
                continue
            opts={k:src.itemcget(item,k) for k in ITEMS[kind].split()}
            coords=[v-(x if i%2==0 else y) for i,v in enumerate(src.coords(item))]
            drawing.append((kind,coords,opts))
        if drawing!=dst._drawing:
            dst.delete('all')
            for kind,coords,opts in drawing:
                getattr(dst,'create_'+kind)(*coords,**opts)
            dst._drawing=drawing
