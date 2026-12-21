import time
from threading import Thread,Event
from gpiozero import Button
class ButtonController:
    def __init__(self,cfg,store):
        self.store=store;self.long=float(cfg["long_press_seconds"]);self.menu=False;self.selection=0
        self.a=Button(int(cfg["button_a_gpio"]),pull_up=True,bounce_time=float(cfg["debounce_seconds"]))
        self.b=Button(int(cfg["button_b_gpio"]),pull_up=True,bounce_time=float(cfg["debounce_seconds"]))
        self.last_activity=time.monotonic();self.along=False;self.blong=False;self.confirm_flatten=False;self.stop=Event()
        self.a.when_pressed=self.touch;self.b.when_pressed=self.touch
        self.a.when_released=self.arelease;self.b.when_released=self.brelease
        Thread(target=self.watch,daemon=True).start()
    def touch(self):self.last_activity=time.monotonic()
    def watch(self):
        sa=sb=None
        while not self.stop.wait(.025):
            n=time.monotonic()
            if self.a.is_pressed and sa is None:sa=n
            if self.b.is_pressed and sb is None:sb=n
            if not self.a.is_pressed:sa=None
            if not self.b.is_pressed:sb=None
            if sa and n-sa>=self.long:self.along=True;sa=None
            if sb and n-sb>=self.long:self.blong=True;sb=None
    def arelease(self):
        self.touch()
        if self.along:
            self.along=False
            if self.menu:self.selection=(self.selection-1)%4
            else:self.store.send_command("UI_PREVIOUS")
        elif self.menu:self.selection=(self.selection+1)%4
        else:self.store.send_command("UI_NEXT")
    def brelease(self):
        self.touch()
        if self.blong:self.blong=False;self.menu=not self.menu;self.store.send_command("UI_MENU")
        elif self.menu:
            actions=["UI_PAUSE_RESUME","UI_FLATTEN","UI_CANCEL","UI_BACK"]
            action=actions[self.selection]
            if action=="UI_FLATTEN" and not self.confirm_flatten:
                self.confirm_flatten=True
                return
            self.confirm_flatten=False
            self.store.send_command(action);self.menu=False
        else:self.store.send_command("UI_SCREEN")
    def close(self):
        self.stop.set();self.a.close();self.b.close()
