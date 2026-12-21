from dataclasses import dataclass
@dataclass(frozen=True)
class Signal:
    action: str
    predicted_return: float
    threshold: float

def generate_signal(predicted_return,min_return,estimated_round_trip_cost,allow_short=False,currently_long=False):
    threshold=min_return+estimated_round_trip_cost
    if predicted_return>threshold: action="HOLD" if currently_long else "BUY"
    elif predicted_return < -threshold:
        action="SELL" if currently_long else ("SHORT" if allow_short else "HOLD")
    else: action="HOLD"
    return Signal(action,predicted_return,threshold)
