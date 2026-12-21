def require_paper_flag(paper):
    if paper is not True: raise RuntimeError("SAFETY STOP: APCA_PAPER=true is mandatory.")
class AlpacaPaperBroker:
    def __init__(self,key,secret,paper):
        require_paper_flag(paper)
        from alpaca.trading.client import TradingClient
        self.client=TradingClient(key,secret,paper=True)
    def account(self): return self.client.get_account()
    def positions(self): return self.client.get_all_positions()
    def submit_bracket_buy(self,symbol,qty,last,stop_pct,take_pct):
        from alpaca.trading.requests import MarketOrderRequest,TakeProfitRequest,StopLossRequest
        from alpaca.trading.enums import OrderSide,TimeInForce,OrderClass
        req=MarketOrderRequest(symbol=symbol,qty=qty,side=OrderSide.BUY,time_in_force=TimeInForce.DAY,
            order_class=OrderClass.BRACKET,
            take_profit=TakeProfitRequest(limit_price=round(last*(1+take_pct),2)),
            stop_loss=StopLossRequest(stop_price=round(last*(1-stop_pct),2)))
        return self.client.submit_order(req)
    def close_position(self,s): return self.client.close_position(s)
    def cancel_all_orders(self): return self.client.cancel_orders()
    def flatten_all(self):
        self.cancel_all_orders()
        return self.client.close_all_positions(cancel_orders=True)
