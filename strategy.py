
import os
import pandas as pd
import numpy as np
import yfinance as yf
import ta
from datetime import datetime, timezone

class Bot:
    def __init__(self, symbol="EURUSD=X", interval="1m", period="1d"):
        self.symbol = symbol
        self.interval = interval
        self.period = period
        self.signal = "Няма сигнал"
        self.confidence = 0
        self.stats = {
            "today_signals": 0,
            "today_buy": 0,
            "today_sell": 0,
            "today_accuracy": 0.0,
            "win": 0,
            "loss": 0,
            "accuracy": 0.0,
        }
        self.chart_data = {
            "times": [], "opens": [], "highs": [], "lows": [], "closes": [],
            "buys": [], "sells": []
        }

    def _compute_signals(self, df: pd.DataFrame):
        # Indicators
        df = df.copy()
        df["EMA5"] = ta.trend.ema_indicator(df["Close"], window=5)
        df["EMA20"] = ta.trend.ema_indicator(df["Close"], window=20)
        df["RSI"] = ta.momentum.rsi(df["Close"], window=14)
        df["MACD"] = ta.trend.macd_diff(df["Close"])
        df["ATR"] = ta.volatility.average_true_range(df["High"], df["Low"], df["Close"], window=14)

        # ATR filter threshold: at least 0.5x average ATR of the set
        atr_threshold = np.nanmean(df["ATR"]) * 0.5

        buy_idx = []
        sell_idx = []

        for i in range(25, len(df) - 1):  # start after warmup, leave one candle for outcome
            checks = []
            row = df.iloc[i]

            # ATR filter
            if not np.isfinite(row["ATR"]) or row["ATR"] < atr_threshold:
                continue

            # EMA cross bias
            if row["EMA5"] > row["EMA20"]:
                checks.append("buy")
            elif row["EMA5"] < row["EMA20"]:
                checks.append("sell")

            # RSI zones
            if row["RSI"] < 30:
                checks.append("buy")
            elif row["RSI"] > 70:
                checks.append("sell")

            # MACD direction
            if row["MACD"] > 0:
                checks.append("buy")
            elif row["MACD"] < 0:
                checks.append("sell")

            if checks.count("buy") >= 2:
                buy_idx.append(i)
            elif checks.count("sell") >= 2:
                sell_idx.append(i)

        return df, buy_idx, sell_idx

    def _evaluate(self, df, buy_idx, sell_idx):
        # Evaluate wins by looking one candle ahead
        wins = 0
        losses = 0
        today = datetime.now(timezone.utc).date()
        today_signals = today_buy = today_sell = 0
        today_wins = today_losses = 0

        for i in buy_idx:
            if i+1 >= len(df): break
            outcome = df["Close"].iloc[i+1] > df["Close"].iloc[i]
            wins += 1 if outcome else 0
            losses += 0 if outcome else 1
            # today stats
            if df.index[i].date() == today:
                today_signals += 1; today_buy += 1
                if outcome: today_wins +=1
                else: today_losses +=1

        for i in sell_idx:
            if i+1 >= len(df): break
            outcome = df["Close"].iloc[i+1] < df["Close"].iloc[i]
            wins += 1 if outcome else 0
            losses += 0 if outcome else 1
            if df.index[i].date() == today:
                today_signals += 1; today_sell += 1
                if outcome: today_wins +=1
                else: today_losses +=1

        total = max(1, wins + losses)
        today_total = max(1, today_wins + today_losses)
        acc = round(100 * wins / total, 2)
        today_acc = round(100 * today_wins / today_total, 2)

        self.stats.update({
            "today_signals": int(today_signals),
            "today_buy": int(today_buy),
            "today_sell": int(today_sell),
            "today_accuracy": today_acc,
            "win": int(wins),
            "loss": int(losses),
            "accuracy": acc,
        })

    def update(self):
        # Download latest data
        try:
            df = yf.download(self.symbol, interval=self.interval, period=self.period, progress=False, auto_adjust=True)
            if df is None or len(df) < 40:
                return

            df, buys, sells = self._compute_signals(df)

            # last signal state
            last_sig = "Няма сигнал"
            last_conf = 0
            if len(buys) and (len(sells)==0 or buys[-1] > sells[-1]):
                last_sig = "Купи"; last_conf = 75
            if len(sells) and (len(buys)==0 or sells[-1] > buys[-1]):
                last_sig = "Продай"; last_conf = 75

            self.signal = last_sig
            self.confidence = last_conf

            # chart data
            self.chart_data = {
                "times": [ts.isoformat() for ts in df.index.to_pydatetime().tolist()],
                "opens": df["Open"].round(6).tolist(),
                "highs": df["High"].round(6).tolist(),
                "lows": df["Low"].round(6).tolist(),
                "closes": df["Close"].round(6).tolist(),
                "buys": buys,
                "sells": sells,
            }

            # stats
            self._evaluate(df, buys, sells)

        except Exception as e:
            # do not crash; keep previous state
            print("Update error:", e)
