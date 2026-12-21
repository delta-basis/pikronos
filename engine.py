import logging,time
from datetime import datetime,timedelta
from .strategy import generate_signal
from .monitor import metrics
log=logging.getLogger(__name__)

class TradingEngine:
    def __init__(self,cfg,store,data,forecaster,broker,risk,events,dry_run=False,simulate=False):
        self.cfg,self.store,self.data,self.forecaster=cfg,store,data,forecaster
        self.broker,self.risk,self.events=broker,risk,events
        self.dry_run,self.simulate=dry_run,simulate
        self.windows={}; self.paused=False; self.last_bar=None
        self.context=cfg.section("market")["context_bars"]; self.samples=cfg.section("model")["sample_count"]
    def commands(self):
        c=self.store.take_command()
        if c=="PAUSE": self.paused=True; self.store.update(status="PAUSED")
        elif c=="RESUME": self.paused=False; self.store.update(status="RUN")
        elif c=="FLATTEN" and self.broker and not self.dry_run: self.broker.flatten_all()
        elif c=="CANCEL" and self.broker and not self.dry_run: self.broker.cancel_all_orders()
    def run_once(self):
        self.commands()
        if self.paused: return
        m=self.cfg.section("market"); now=datetime.now().astimezone()
        if self.simulate: self.fake_bars()
        else:
            self.windows=self.data.history(m["symbols"],now-timedelta(days=m["history_days"]),m["bar_minutes"])
        if not self.windows or any(len(x)<32 for x in self.windows.values()): return
        key=max(str(x.index[-1]) for x in self.windows.values())
        if key==self.last_bar: return
        self.last_bar=key
        if now.strftime("%H:%M")>=m["flatten_time"]:
            if self.broker and not self.dry_run and not self.simulate: self.broker.flatten_all()
            self.store.update(status="FLAT"); return
        self.trade_cycle(now)
    def fake_bars(self):
        import numpy as np,pandas as pd
        ts=pd.Timestamp.now(tz="UTC").floor("5min")
        for s in self.cfg.section("market")["symbols"]:
            df=self.windows.get(s)
            px=float(df.close.iloc[-1]) if df is not None and len(df) else 100+abs(hash(s))%100
            close=px*(1+np.random.normal(0,.001))
            row={"open":px,"high":max(px,close)*1.001,"low":min(px,close)*.999,
                 "close":close,"volume":10000,"amount":close*10000}
            df=pd.concat([df,pd.DataFrame([row],index=[ts])]) if df is not None else pd.DataFrame([row],index=[ts])
            self.windows[s]=df.tail(512)
    def trade_cycle(self,now):
        m,s,r=self.cfg.section("market"),self.cfg.section("strategy"),self.cfg.section("risk")
        t=time.perf_counter()
        try: forecasts=self.forecaster.predict_many(self.windows,self.context,m["forecast_horizon_bars"],self.samples,m["bar_minutes"])
        except Exception as e: log.exception("Forecast error"); self.store.update(last_error=str(e)); return
        elapsed=time.perf_counter()-t; positions={}; exposure=0; day_pl=0
        if self.broker and not self.simulate:
            try:
                positions={p.symbol:p for p in self.broker.positions()}
                exposure=sum(abs(float(p.market_value)) for p in positions.values())
                a=self.broker.account(); day_pl=float(a.equity)-float(a.last_equity)
                self.store.update(equity=float(a.equity),day_pl=day_pl)
            except Exception: log.exception("Broker refresh failed")
        for symbol,f in forecasts.items():
            df=self.windows[symbol]; last=float(df.close.iloc[-1]); pos=positions.get(symbol)
            qty=float(pos.qty) if pos else 0
            sig=generate_signal(f.median_return,s["min_predicted_return"],s["estimated_round_trip_cost"],s["allow_short"],qty>0)
            bars=[{"timestamp":str(ts),**{k:float(v) for k,v in row.items()}} for ts,row in df.tail(50).iterrows()]
            self.store.update_symbol(symbol,bars=bars,forecast=f.close_path,forecast_at=now.isoformat(),
                forecast_seconds=f.elapsed_seconds,signal=sig.action,position_qty=qty,
                entry_price=float(pos.avg_entry_price) if pos else 0,last_price=last,
                unrealized_pl=float(pos.unrealized_pl) if pos else 0,error=None)
            self.events.write(now.isoformat(),"forecast",symbol,{"return":f.median_return,"path":f.close_path,"elapsed":f.elapsed_seconds})
            self.events.write(now.isoformat(),"signal",symbol,sig.__dict__)
            if self.broker and not self.dry_run and not self.simulate:
                if sig.action=="SELL": self.broker.close_position(symbol); self.risk.record_trade()
                elif sig.action=="BUY":
                    amount=float(r["max_position_usd"])
                    decision=self.risk.check(symbol,amount,exposure,day_pl,now)
                    if decision.allowed:
                        order=self.broker.submit_bracket_buy(symbol,max(1,int(amount/last)),last,s["stop_loss_pct"],s["take_profit_pct"])
                        self.events.write(now.isoformat(),"order",symbol,{"id":str(order.id)})
                        self.risk.record_trade()
                    else: self.store.update(risk_status=decision.reason)
        rss,temp=metrics()
        self.store.update(inference_seconds=elapsed,rss_mb=rss,cpu_temp_c=temp,
            trades_today=self.risk.trades_today,risk_status="TEMP_WARNING" if temp and temp>75 else "OK")
    def run_forever(self,stop):
        while not stop.is_set():
            try: self.run_once()
            except Exception as e: log.exception("Engine cycle failed"); self.store.update(last_error=str(e))
            stop.wait(max(1,int(self.cfg.section("market")["poll_seconds"])))
