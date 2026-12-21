# PiKronos

Educational **Alpaca PAPER-only** day-trading research project for Raspberry Pi 4 Model B (4GB), Raspberry Pi OS 64-bit, a 240x240 no-CS ST7789 SPI TFT and two tact switches.

> No profitability is claimed. Paper fills are generally more optimistic than live fills: live execution adds spread, latency, queue position, partial fills, market impact and liquidity constraints. Never use live brokerage credentials.

## Architecture and tree

```text
PiKronos/
├── config.yaml                 # symbols, model, risk, hardware settings
├── main.py                     # modes, lifecycle and shutdown
├── requirements.txt
├── pikronos/
│   ├── config.py, data.py, forecaster.py, strategy.py, risk.py, broker.py
│   ├── engine.py, state.py, storage.py, monitor.py
│   └── ui/{display.py,screens.py,buttons.py,app.py}
├── ui/                          # compatibility import wrappers
├── tools/{display_test.py,buttons_test.py,benchmark.py,backtest.py}
├── server/remote_inference.py
├── tests/
└── pikronos.service
```

## Wiring

| GM1130-V1.0 display | BCM pin |
|---|---|
| GND | GND |
| VCC | 3.3V only — never 5V |
| SCL | GPIO11 / SCLK |
| SDA | GPIO10 / MOSI |
| RES | GPIO22 |
| DC | GPIO17 |
| BLK | GPIO27 |

There is no physical CS pin. The driver may select an internal dummy SPI CS channel; no CS wire is connected. Default SPI mode is 3. If blank or garbled, try mode 0, reduce speed to 8MHz, and check rotation. SPI mode, speed and rotation are in config. Backlight supports driver PWM or on.

Buttons connect GPIO5 and GPIO6 individually to GND. Internal pull-ups, 50ms debounce, 0.8s long press. No joystick or other inputs.

## Install (64-bit Raspberry Pi OS)

```bash
sudo apt update && sudo apt full-upgrade -y
sudo raspi-config   # Interface Options -> SPI -> Enable
sudo reboot
sudo apt install -y git python3-venv python3-dev build-essential python3-pil python3-numpy python3-spidev python3-rpi.gpio libopenblas-dev libjpeg-dev zlib1g-dev
git clone <your-repository-url> PiKronos
cd PiKronos
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install --upgrade pip wheel
pip install -r requirements.txt
```

### PyTorch / Kronos

Install an **ARM64 CPU** PyTorch wheel compatible with your exact Raspberry Pi OS and Python version. Use the official PyTorch install selector (Linux / Pip / CPU) and verify architecture; do not install x86_64 wheels. Then verify:

```bash
python -c "import torch; print(torch.__version__)"
git clone https://github.com/shiyu-coder/Kronos.git vendor/Kronos
cd vendor/Kronos && pip install -r requirements.txt && cd ../..
```

Make the upstream `model` package importable (editable install if supported, or add the clone root to `PYTHONPATH`). TODO: upstream packaging instructions can change; check its current README. Kronos model card documents imports `Kronos`, `KronosTokenizer`, `KronosPredictor`, loading `NeoQuasar/Kronos-small` and `NeoQuasar/Kronos-Tokenizer-base`, then `predictor.predict(df, x_timestamp, y_timestamp, pred_len, T, top_p, sample_count)`. The adapter uses that documented call and `torch.inference_mode()` on CPU.

### ST7789 driver

A mode-configurable fork with no-CS panel support is described at https://github.com/rusconi/Rpi-ST7789. Inspect its current README and pin a tested commit before deployment. Example install:

```bash
pip install git+https://github.com/rusconi/Rpi-ST7789.git
```

The project expects `import ST7789` and a constructor accepting `mode=`. Fork APIs differ; adjust only `pikronos/ui/display.py` if needed. TODO: verify dummy-CS constant and `set_backlight()` behavior against the exact installed fork/GM1130 board. The display test must pass before proceeding.

## Credentials

```bash
cp .env.example .env
chmod 600 .env
nano .env
```

Use only Alpaca paper keys; set `APCA_PAPER=true`. Keys are read from environment/.env and never logged. Broker creation is blocked unless both config `paper_only: true` and environment `APCA_PAPER=true`; SDK is explicitly constructed with `paper=True`.

## Test order

1. Display first: `python tools/display_test.py`
2. Buttons: `python tools/buttons_test.py`
3. Simulated UI/data: `python main.py --simulate`
4. Unit tests: `pytest -q`
5. Model benchmark: `python tools/benchmark.py`
6. Real Alpaca data + Kronos, no orders: `python main.py --dry-run`
7. Only after validating all safeguards: `python main.py` (paper account only)

PC rendering: `python main.py --simulate --no-display`; PNGs go to `output/`.

## Modes and operations

- `--simulate`: synthetic random-walk bars and fake forecasts; no broker/model required.
- `--no-display`: writes rendered UI images to PNG.
- `--dry-run`: real Alpaca data and real forecasts, no orders.
- Default: paper orders only.

Edit `config.yaml` for 1m/5m bars, watchlist, context (32–512), forecast horizon, thresholds, estimated costs, bracket stop/take, risk caps, pins and screen dim/sleep. Default: 10 liquid large caps, 5m, context 256, one sample, long-only, no overnight. CPU temp warns above 75°C; RSS is logged to status.

## Remote inference

On a separate machine with Kronos and this package installed:

```bash
uvicorn server.remote_inference:app --host 0.0.0.0 --port 8000
```

Set `model.remote_enabled: true` and `remote_url` on Pi. HTTP failure is caught by the engine, which skips that cycle rather than trading on absent forecasts. TODO: add health-based local fallback and authentication before exposing the service beyond a trusted LAN.

## Persistence, shutdown, service

SQLite stores forecast, signal and order events in `data/pikronos.sqlite3`; rotating log is `logs/pikronos.log`. SIGINT/SIGTERM cancels open orders and optionally flattens if `risk.flatten_on_shutdown: true`.

```bash
sudo cp pikronos.service /etc/systemd/system/pikronos.service
sudo systemctl daemon-reload
sudo systemctl enable --now pikronos
journalctl -u pikronos -f
```

Edit service user and paths first.

## Backtest

`tools/backtest.py --csv bars.csv` expects `timestamp,open,high,low,close,volume` and charges configurable per-side slippage and per-share fees. Important: current script is a transparent next-bar persistence-proxy smoke test, **not a Kronos backtest**. Replace its proxy with saved Kronos forecasts before interpreting results. A robust replay still needs market-calendar/holiday handling, corporate-action adjustment, survivorship-bias controls, realistic bracket fills and the same full risk/execution lifecycle as live paper mode.

## Explicit limitations / assumptions

- US equities and Alpaca IEX by default; SIP may require entitlement.
- Historical bars are polled as snapshots, not streamed; production should use streaming finalized bars and a market calendar for holidays, early closes, pre-market and gaps.
- Kronos upstream documents per-symbol predictor calls, not a multi-symbol tensor batch. Current implementation performs a single scheduler pass over symbols but invokes the documented predictor API per symbol. Do not claim model-level batching.
- Startup benchmark explores smaller context/sample candidates, but does not yet implement true adaptive alternating-symbol scheduling when the whole watchlist misses the budget.
- Median-of-sampled-paths is approximated by the upstream predictor's `sample_count` output behavior; verify exact sampling aggregation against the current Kronos source.
- `amount=close*volume` is a placeholder convention; verify upstream data semantics.
- Order/fill reconciliation, idempotent recovery, partial-fill handling, bracket lifecycle, daily P&L baseline, holiday calendar, and full flatten confirmation/menu UX require further hardening. Do not deploy unattended until these are implemented and tested.
- The included UI is a working 3-screen Pillow renderer, but menu presentation and two-press flatten confirmation need hardware acceptance testing.
- This is educational software, not investment advice or a profitable strategy claim.
