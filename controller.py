"""Frente del controlador y mando mantenido Spray."""
import tkinter as tk


class Controller(tk.Canvas):
    def __init__(self, parent, menu, menu_up, enter, select, spray):
        super().__init__(parent, width=438, height=122, bg="#1c1f24", highlightthickness=0)
        self.repeat = None
        self.create_rectangle(4, 3, 342, 118, fill="#171819", outline="#66696a", width=2)
        for x in (15, 332):
            for y in (14, 108):
                self.create_oval(x-3,y-3,x+3,y+3, fill="#777879", outline="#333333")
                self.create_line(x-2,y+1,x+2,y-1)
        for x, label, callback in ((73, "MENU", menu), (263, "ENTER", enter)):
            self.create_rectangle(x-33, 45, x+33, 78, fill="#303132", outline="#888888", tags=label)
            self.create_text(x, 61, text=label, fill="#eceae1", tags=label)
            self.tag_bind(label, "<Button-1>", lambda _, cb=callback: cb())
        self.create_rectangle(40, 27, 106, 45, fill="#303132", outline="#888888", tags="menu_up")
        self.create_text(73, 35, text="▲", fill="#eceae1", tags="menu_up")
        self.tag_bind("menu_up", "<Button-1>", lambda _: menu_up())
        self.create_text(168, 27, text="SELECT", fill="#eceae1")
        for y, icon, step in ((49, "▲", 1), (75, "▼", -1)):
            self.create_rectangle(140, y-13, 196, y+13, fill="#303132", outline="#777777", tags=icon)
            self.create_text(168, y, text=icon, fill="#eceae1", tags=icon)
            self.tag_bind(icon, "<Button-1>", lambda _, n=step: self.press(lambda: select(n)))
        self.bind("<ButtonRelease-1>", self.release)
        self.create_text(391,16,text="SPRAY", fill="white")
        for y, name, enabled in ((35,"ON",True),(99,"OFF",False)):
            self.create_text(391,y,text=name,fill="#eeeeee",tags=name)
            self.tag_bind(name,"<Button-1>",lambda _, v=enabled: spray(v))
        self.create_oval(378,54,404,80, fill="#777777", outline="#b5b6b6",tags="lever")
        self.lever = self.create_line(391,67,391,86,width=8,capstyle="round",fill="#c6c9cb",tags="lever")
        self.enabled = False
        self.tag_bind("lever","<Button-1>",lambda _: spray(not self.enabled))

    def press(self, callback):
        self.release()
        callback()
        def repeat():
            callback()
            self.repeat = self.after(60, repeat)
        self.repeat = self.after(420, repeat)

    def release(self, event=None):
        if self.repeat is not None:
            self.after_cancel(self.repeat)
            self.repeat = None

    def show(self, enabled):
        self.enabled = enabled
        self.coords(self.lever,391,67,391,48 if enabled else 86)
