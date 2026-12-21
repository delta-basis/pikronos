import argparse,logging,os,signal,threading
from pathlib import Path
from logging.handlers import RotatingFileHandler
from datetime import datetime,timedelta
from dotenv import load_dotenv
from pikronos.config import Config
from pikronos.state import StateStore
from pikronos.storage import EventStore
from pikronos.risk import RiskManager
from pikronos.forecaster import FakeForecaster,KronosForecaster,RemoteForecaster,benchmark_forecaster
from pikronos.engine import TradingEngine
from pikronos.ui.app import UIApp

def main():
    p=argparse.ArgumentParser();p.add_argument("--simulate",action="store_true");p.add_argument("--no-display",action="store_true")
    p.add_argument("--dry-run",action="store_true");p.add_argument("--config",default="config.yaml");a=p.parse_args()
    load_dotenv();c=Config.load(a.config)
    logpath=Path(c.section("app")["log_file"]);logpath.parent.mkdir(parents=True,exist_ok=True)
    logging.basicConfig(level=getattr(logging,c.section("app")["log_level"]),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        handlers=[RotatingFileHandler(logpath,maxBytes=2000000,backupCount=4),logging.StreamHandler()])
    log=logging.getLogger("PiKronos");symbols=c.section("market")["symbols"]
    store=StateStore(symbols);events=EventStore(c.section("app")["database"])
    ui=UIApp(c,store,a.no_display) if c.section("display")["enabled"] else None
    if ui:ui.start()
    stop=threading.Event()
    def shutdown(*_):stop.set()
    signal.signal(signal.SIGINT,shutdown);signal.signal(signal.SIGTERM,shutdown)
    broker=data=forecaster=None
    try:
        if a.simulate:forecaster=FakeForecaster()
        else:
            key=os.getenv("APCA_API_KEY_ID");secret=os.getenv("APCA_API_SECRET_KEY")
            paper=os.getenv("APCA_PAPER","").lower() in ("true","1","yes")
            if not a.dry_run:
                if c.section("risk")["paper_only"] is not True or paper is not True:
                    raise RuntimeError("Refusing startup: set APCA_PAPER=true; live mode is prohibited.")
                if not key or not secret:raise RuntimeError("Missing Alpaca paper credentials.")
                from pikronos.broker import AlpacaPaperBroker
                broker=AlpacaPaperBroker(key,secret,paper)
            elif not key or not secret:raise RuntimeError("Dry-run requires Alpaca data credentials.")
            from pikronos.data import AlpacaMarketData
            data=AlpacaMarketData(key,secret,c.section("market")["feed"])
            mc=c.section("model")
            forecaster=RemoteForecaster(mc["remote_url"]) if mc["remote_enabled"] else KronosForecaster(mc["model_id"],mc["tokenizer_id"])
        risk=RiskManager({**c.section("risk"),**c.section("market")},c.section("app")["timezone"])
        engine=TradingEngine(c,store,data,forecaster,broker,risk,events,a.dry_run,a.simulate)
        if not a.simulate:
            frames=data.history(symbols,datetime.now().astimezone()-timedelta(days=10),c.section("market")["bar_minutes"])
            engine.windows=frames
            if any(len(x) for x in frames.values()):
                context,samples,seconds=benchmark_forecaster(forecaster,frames,c.section("market")["context_bars"],
                    c.section("market")["forecast_horizon_bars"],c.section("model")["sample_count"],
                    c.section("market")["bar_minutes"]*60,c.section("market")["bar_minutes"])
                engine.context,engine.samples=context,samples
                log.info("Selected context=%s samples=%s benchmark=%.2fs",context,samples,seconds)
        log.info("Started: %s", "SIMULATE" if a.simulate else "DRY-RUN" if a.dry_run else "PAPER")
        engine.run_forever(stop)
    except Exception:
        log.exception("Fatal startup/runtime error");store.update(status="HALTED",last_error="Fatal startup/runtime error");raise
    finally:
        try:
            if broker:
                broker.cancel_all_orders()
                if c.section("risk")["flatten_on_shutdown"]:broker.flatten_all()
        except Exception:log.exception("Broker shutdown cleanup failed")
        if ui:ui.close()
        events.close()
if __name__=="__main__":main()
