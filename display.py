import logging
class Display:
    def __init__(self,cfg,no_display=False):
        self.cfg=cfg;self.no_display=no_display;self.driver=None
        if not no_display:
            import ST7789
            # Dummy SPI CS is internal only; the panel has no CS wire.
            self.driver=ST7789.ST7789(port=int(cfg["spi_port"]),cs=ST7789.BG_SPI_CS_FRONT,
                dc=17,rst=22,backlight=27,width=240,height=240,rotation=int(cfg["rotation"]),
                spi_speed_hz=int(cfg["spi_speed_hz"]),mode=int(cfg["spi_mode"]))
            self.driver.begin()
            self.driver.set_backlight(1 if cfg["backlight_mode"]=="on" else cfg["backlight_brightness"])
    def show(self,image,filename=None):
        image=image.convert("RGB").resize((240,240))
        if self.no_display:
            if filename:
                from pathlib import Path
                Path(filename).parent.mkdir(parents=True,exist_ok=True);image.save(filename)
        else:self.driver.display(image)
    def backlight(self,v):
        if self.driver and hasattr(self.driver,"set_backlight"):self.driver.set_backlight(max(0,min(1,v)))
    def close(self):
        if self.driver:self.backlight(0)
