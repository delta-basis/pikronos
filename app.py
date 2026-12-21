import time
from threading import Thread,Event
from . import screens
from .display import Display
from .buttons import ButtonController
class UIApp:
    def __init__(self,cfg,store,no_display=False):
        self.cfg,self.store=cfg,store;self.display=Display(cfg.section("display"),no_display)
        self.buttons=ButtonController(cfg.section("buttons"),store) if cfg.section("buttons").get("enabled",True) else None
        self.screen=0;self.selected=0;self.menu=False;self.stop=Event();self.thread=Thread(target=self.loop,daemon=True)
    def start(self):self.thread.start()
    def loop(self):
        while not self.stop.wait(.25):
            s=self.store.snapshot();cmd=self.store.take_command()
            if cmd=="UI_NEXT":self.selected=(self.selected+1)%len(s.symbols)
            elif cmd=="UI_PREVIOUS":self.selected=(self.selected-1)%len(s.symbols)
            elif cmd=="UI_SCREEN":self.screen=(self.screen+1)%3
            elif cmd=="UI_PAUSE_RESUME":self.store.send_command("RESUME" if s.status=="PAUSED" else "PAUSE")
            elif cmd=="UI_FLATTEN":self.store.send_command("FLATTEN")
            elif cmd=="UI_CANCEL":self.store.send_command("CANCEL")
            elif cmd=="UI_MENU":self.menu=not self.menu
            syms=list(s.symbols.values())
            im=screens.menu_screen(self.buttons.selection if self.buttons else 0, self.buttons.confirm_flatten if self.buttons else False) if self.menu else (screens.overview(s,self.selected) if self.screen==0 else screens.detail(syms[self.selected]) if self.screen==1 else screens.status_screen(s))
            self.display.show(im,"output/screen.png" if self.display.no_display else None)
            if self.buttons:
                idle=time.monotonic()-self.buttons.last_activity
                dim=self.cfg.section("display")["dim_after_seconds"];sleep=self.cfg.section("display")["sleep_after_seconds"]
                self.display.backlight(0 if idle>sleep else .2 if idle>dim else 1)
    def close(self):
        self.stop.set()
        if self.buttons:self.buttons.close()
        self.display.close()
