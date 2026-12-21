from PIL import Image,ImageDraw,ImageFont
from datetime import datetime
W=H=240
BG=(8,12,18); WHITE=(235,242,248); MUTED=(135,151,166); GREEN=(45,220,135); RED=(255,85,90); BLUE=(75,165,255); PANEL=(17,25,35)
def ft(n=10,b=False):
    p="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if b else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    try:return ImageFont.truetype(p,n)
    except OSError:return ImageFont.load_default()
def base(title,status):
    im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im);d.rectangle((0,0,W,24),fill=PANEL)
    d.text((5,5),title,font=ft(12,True),fill=WHITE);d.rounded_rectangle((190,3,235,21),4,fill=(24,80,55))
    d.text((195,6),"PAPER",font=ft(9,True),fill=GREEN);d.text((5,226),"PiKronos | "+status,font=ft(8),fill=MUTED)
    return im,d
def overview(s,selected=0):
    im,d=base(f"DAY ${s.day_pl:+.0f}",s.status)
    for i,x in enumerate(list(s.symbols.values())[:10]):
        y=29+i*19
        if i==selected:d.rounded_rectangle((3,y-1,237,y+17),3,fill=(32,48,65))
        d.text((7,y+2),x.symbol[:6],font=ft(10,True),fill=WHITE)
        d.text((77,y+2),f"{x.position_qty:g}",font=ft(9),fill=WHITE)
        d.text((125,y+2),f"{x.unrealized_pl:+.0f}",font=ft(9),fill=GREEN if x.unrealized_pl>=0 else RED)
        arrow="↑" if x.signal=="BUY" else "↓" if x.signal=="SELL" else "·"
        d.text((211,y+1),arrow,font=ft(13,True),fill=GREEN if arrow=="↑" else RED if arrow=="↓" else MUTED)
    return im
def detail(s):
    im,d=base(s.symbol,"RUN"); bars=s.bars[-32:]
    if bars:
        lo=min(x["low"] for x in bars);hi=max(x["high"] for x in bars);span=max(hi-lo,1e-6);step=218/max(1,len(bars))
        yy=lambda v:105-int((v-lo)/span*65)
        for i,b in enumerate(bars):
            x=8+i*step+step/2;c=GREEN if b["close"]>=b["open"] else RED
            d.line((x,yy(b["high"]),x,yy(b["low"])),fill=c)
            d.rectangle((x-2,min(yy(b["open"]),yy(b["close"])),x+2,max(yy(b["open"]),yy(b["close"]))+1),fill=c)
        pts=[]
        for j,v in enumerate(s.forecast):
            y=105-int((v-lo)/span*65);pts.append((8+(len(bars)+j)*step+step/2,y))
        if len(pts)>1:d.line(pts,fill=BLUE,width=2)
    d.text((7,116),f"POS {s.position_qty:g} ENTRY {s.entry_price:.2f}",font=ft(9),fill=WHITE)
    d.text((7,134),f"P&L {s.unrealized_pl:+.2f}",font=ft(10,True),fill=GREEN if s.unrealized_pl>=0 else RED)
    d.text((7,153),f"LAST {s.last_price:.2f} {s.signal}",font=ft(9),fill=WHITE)
    age="n/a"
    if s.forecast_at:
        try:age=f"{max(0,int((datetime.now().astimezone()-datetime.fromisoformat(s.forecast_at).astimezone()).total_seconds()/60))}m"
        except ValueError:pass
    d.text((7,172),f"FORECAST AGE {age}",font=ft(9),fill=(255,196,75))
    return im
def status_screen(s):
    im,d=base("SYSTEM STATUS",s.status)
    rows=[("EQUITY",f"${s.equity:,.0f}"),("DAY P&L",f"${s.day_pl:+.2f}"),("TRADES",str(s.trades_today)),
      ("RISK",s.risk_status),("INFERENCE",f"{s.inference_seconds:.1f}s"),
      ("CPU TEMP",f"{s.cpu_temp_c:.1f} C" if s.cpu_temp_c is not None else "n/a"),
      ("RSS",f"{s.rss_mb:.0f} MB"),("ERROR",(s.last_error or "none")[:22])]
    for i,(k,v) in enumerate(rows):
        y=34+i*22;d.text((7,y),k,font=ft(9,True),fill=MUTED)
        d.text((95,y),v,font=ft(9),fill=RED if k=="CPU TEMP" and s.cpu_temp_c and s.cpu_temp_c>75 else WHITE)
    return im
def menu_screen(selection=0,confirm=False):
    im,d=base("MENU","RUN");d.text((8,34),"CONFIRM FLATTEN" if confirm else "SELECT",font=ft(10,True),fill=(255,196,75))
    for i,v in enumerate(["Pause / Resume","Flatten all","Cancel orders","Back"]):
        y=65+i*32
        if i==selection:d.rounded_rectangle((5,y-4,235,y+20),4,fill=(32,48,65))
        d.text((13,y),v,font=ft(12),fill=WHITE)
    return im
