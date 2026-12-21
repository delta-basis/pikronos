from datetime import datetime
import pandas as pd

OHLCV=["open","high","low","close","volume","amount"]

class AlpacaMarketData:
    def __init__(self,key,secret,feed="iex"):
        from alpaca.data.historical import StockHistoricalDataClient
        self.client=StockHistoricalDataClient(key,secret); self.feed=feed
    def history(self,symbols,start,minutes):
        from alpaca.data.requests import StockBarsRequest
        from alpaca.data.timeframe import TimeFrame,TimeFrameUnit
        from alpaca.data.enums import DataFeed
        tf=TimeFrame(minutes,TimeFrameUnit.Minute)
        req=StockBarsRequest(symbol_or_symbols=symbols,start=start,timeframe=tf,
            feed=DataFeed.IEX if self.feed.lower()=="iex" else DataFeed.SIP)
        result=self.client.get_stock_bars(req).df
        out={}
        for s in symbols:
            try:
                df=result.xs(s,level=0).copy()
                df.index=pd.to_datetime(df.index,utc=True)
                df["amount"]=df["close"]*df["volume"]
                out[s]=df[OHLCV].tail(512)
            except (KeyError,AttributeError):
                out[s]=pd.DataFrame(columns=OHLCV)
        return out
