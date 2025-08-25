
# Trading Bot Pocket Pro (ATR edition)

- Реални сигнали на 1 минута по **EMA(5/20) + RSI(14) + MACD**, с **ATR филтър** за избягване на фалшиви сигнали.
- Български UI, тъмна тема, интерактивна свещова графика (Plotly) със стрелки BUY/SELL.
- Вграден Pocket Option.
- Health check към `/api/status` за авто-ресет в Render.

## Настройки чрез env vars
- `SYMBOL` (по подразбиране `EURUSD=X`, може `BTC-USD`, `AAPL`, и др.)
- `INTERVAL` (напр. `1m`)
- `PERIOD` (напр. `1d`)
- `INTERVAL_SEC` — период за обновяване (по подразбиране 60 сек)
- `POCKET_URL` — URL на Pocket Option

## Deploy (Render)
- Build: `pip install -r requirements.txt`
- Start: `python app.py`
