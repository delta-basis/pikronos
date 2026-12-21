from dataclasses import dataclass, field, asdict
from threading import RLock
from datetime import datetime, timezone
from typing import Any

@dataclass
class SymbolState:
    symbol: str
    bars: list[dict[str, Any]] = field(default_factory=list)
    forecast: list[float] = field(default_factory=list)
    forecast_at: str | None = None
    forecast_seconds: float = 0.0
    signal: str = "HOLD"
    position_qty: float = 0.0
    entry_price: float = 0.0
    last_price: float = 0.0
    unrealized_pl: float = 0.0
    error: str | None = None

@dataclass
class BotSnapshot:
    status: str = "RUN"
    day_pl: float = 0.0
    equity: float = 0.0
    trades_today: int = 0
    inference_seconds: float = 0.0
    cpu_temp_c: float | None = None
    rss_mb: float = 0.0
    risk_status: str = "OK"
    last_error: str | None = None
    symbols: dict[str, SymbolState] = field(default_factory=dict)
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class StateStore:
    def __init__(self, symbols):
        self._lock = RLock()
        self._state = BotSnapshot(symbols={s: SymbolState(s) for s in symbols})
        self._commands = []
    def update(self, **kw):
        with self._lock:
            for k,v in kw.items(): setattr(self._state,k,v)
            self._state.updated_at = datetime.now(timezone.utc).isoformat()
    def update_symbol(self, symbol, **kw):
        with self._lock:
            for k,v in kw.items(): setattr(self._state.symbols[symbol],k,v)
            self._state.updated_at = datetime.now(timezone.utc).isoformat()
    def snapshot(self):
        with self._lock:
            data=asdict(self._state)
            data["symbols"]={k:SymbolState(**v) for k,v in data["symbols"].items()}
            return BotSnapshot(**data)
    def send_command(self, cmd):
        with self._lock: self._commands.append(cmd)
    def take_command(self):
        with self._lock: return self._commands.pop(0) if self._commands else None
