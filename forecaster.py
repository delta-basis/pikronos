from dataclasses import dataclass
import time
import numpy as np
import pandas as pd

@dataclass
class Forecast:
    symbol: str
    close_path: list[float]
    median_return: float
    elapsed_seconds: float
    sample_count: int
    context_bars: int

class FakeForecaster:
    def predict_many(self,windows,context,horizon,samples,bar_minutes):
        out={}
        for s,df in windows.items():
            last=float(df.close.iloc[-1])
            path=last*np.cumprod(1+np.random.default_rng(abs(hash(s))%(2**32)).normal(0,.0015,horizon))
            out[s]=Forecast(s,path.tolist(),float(path[-1]/last-1),.01,samples,context)
        return out

class KronosForecaster:
    def __init__(self,model_id,tokenizer_id,device="cpu"):
        import torch
        torch.set_num_threads(2)
        from model import Kronos,KronosTokenizer,KronosPredictor
        tok=KronosTokenizer.from_pretrained(tokenizer_id)
        model=Kronos.from_pretrained(model_id)
        self.torch=torch
        self.predictor=KronosPredictor(model,tok,device=device,max_context=512)
    def predict_many(self,windows,context,horizon,samples,bar_minutes):
        # Upstream README documents per-symbol predictor.predict, not a batched tensor API.
        out={}
        for symbol,frame in windows.items():
            if len(frame)<32: continue
            x=frame.tail(context)
            xdf=x[["open","high","low","close","volume","amount"]].copy()
            xt=pd.Series(pd.to_datetime(x.index).tz_localize(None))
            yt=pd.Series(pd.date_range(xt.iloc[-1]+pd.Timedelta(minutes=bar_minutes),
                                       periods=horizon,freq=f"{bar_minutes}min"))
            t=time.perf_counter()
            with self.torch.inference_mode():
                pred=self.predictor.predict(df=xdf,x_timestamp=xt,y_timestamp=yt,
                    pred_len=horizon,T=1.0,top_p=.9,sample_count=samples)
            elapsed=time.perf_counter()-t
            path=pred["close"].astype(float).tolist()
            out[symbol]=Forecast(symbol,path,float(path[-1]/float(xdf.close.iloc[-1])-1),
                                 elapsed,samples,context)
        return out

class RemoteForecaster:
    def __init__(self,url,timeout=20): self.url=url.rstrip("/"); self.timeout=timeout
    def predict_many(self,windows,context,horizon,samples,bar_minutes):
        import requests
        payload={s:[{"timestamp":str(ts),**{k:float(v) for k,v in row.items()}}
                    for ts,row in df.tail(context).iterrows()] for s,df in windows.items()}
        r=requests.post(self.url+"/forecast",json={"windows":payload,"context":context,
            "horizon":horizon,"samples":samples,"bar_minutes":bar_minutes},timeout=self.timeout)
        r.raise_for_status()
        return {s:Forecast(s,v["close_path"],v["median_return"],v["elapsed_seconds"],samples,context)
                for s,v in r.json().items()}

def benchmark_forecaster(forecaster,windows,context,horizon,samples,bar_seconds,bar_minutes):
    budget=bar_seconds*.5
    candidates=list(dict.fromkeys((c,n) for c in (context,256,128,64,32)
                                  for n in (samples,1) if c<=context and n<=samples))
    best=(min(context,32),1,float("inf"))
    for c,n in candidates:
        t=time.perf_counter()
        try: forecaster.predict_many(windows,c,horizon,n,bar_minutes)
        except Exception: continue
        elapsed=time.perf_counter()-t
        if elapsed<=budget and c*n>best[0]*best[1]: best=(c,n,elapsed)
    return best
