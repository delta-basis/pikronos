from dataclasses import dataclass
from zoneinfo import ZoneInfo
@dataclass
class RiskDecision:
    allowed: bool
    reason: str
class RiskManager:
    def __init__(self,cfg,timezone_name="America/New_York"):
        self.cfg=cfg; self.tz=ZoneInfo(timezone_name); self.trades_today=0; self.halted=False
    def regular_hours(self,now):
        x=now.astimezone(self.tz)
        return x.weekday()<5 and self.cfg.get("regular_open","09:30")<=x.strftime("%H:%M")<self.cfg.get("regular_close","16:00")
    def check(self,symbol,order_notional,total_exposure,day_pl,now):
        if self.halted: return RiskDecision(False,"HALTED")
        if day_pl<=-abs(float(self.cfg["daily_loss_cap_usd"])):
            self.halted=True; return RiskDecision(False,"DAILY_LOSS_CAP")
        if not self.regular_hours(now): return RiskDecision(False,"OUTSIDE_REGULAR_HOURS")
        if self.trades_today>=int(self.cfg["max_trades_per_day"]): return RiskDecision(False,"MAX_TRADES_PER_DAY")
        if order_notional>float(self.cfg["max_position_usd"]): return RiskDecision(False,"MAX_POSITION_SIZE")
        if total_exposure+order_notional>float(self.cfg["max_total_exposure_usd"]): return RiskDecision(False,"MAX_TOTAL_EXPOSURE")
        return RiskDecision(True,"OK")
    def record_trade(self): self.trades_today+=1
    def reset_day(self): self.trades_today=0; self.halted=False
