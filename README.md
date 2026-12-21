# Kronos Pi Trading Bot

A [Kronos](https://github.com/shiyu-coder/Kronos)-powered trading bot running on a Raspberry Pi 4, with a 1.3" TFT LCD display and two-button control.

> **Warning:** This is a hobby project, not financial advice. Trading can lose you money. Use it at your own risk.

## Hardware

- Raspberry Pi 4 Model B (4GB)
- 1.3" TFT LCD display (TODO: driver chip and resolution)
- 2 push buttons
- microSD card and power supply

## Wiring

| Part | Pi pin (BCM GPIO) |
|---|---|
| Button 1 | TODO |
| Button 2 | TODO |
| LCD SCL | TODO |
| LCD SDA | TODO |
| LCD DC | TODO |
| LCD RES | TODO |
| LCD CS (if present) | TODO |

## Controls

| Button | Action |
|---|---|
| 1 | TODO |
| 2 | TODO |

## Setup

```bash
git clone https://github.com/USERNAME/kronos-bot.git
cd kronos-bot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Put your own keys in `.env`. Never commit that file, and don't give the API key withdrawal permission.

## Run

```bash
python main.py
```

## Credits

Forecasting uses [Kronos](https://github.com/shiyu-coder/Kronos) by its original authors.

## License

MIT. See [LICENSE](LICENSE).
