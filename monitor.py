import os
from pathlib import Path
import psutil

def metrics():
    rss=psutil.Process(os.getpid()).memory_info().rss/1048576
    temp=None
    try:
        for sensors in psutil.sensors_temperatures().values():
            if sensors: temp=float(sensors[0].current); break
    except (AttributeError,OSError): pass
    if temp is None:
        try: temp=int(Path("/sys/class/thermal/thermal_zone0/temp").read_text())/1000
        except (OSError,ValueError): pass
    return rss,temp
