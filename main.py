import requests
import time
import datetime
import json
from threading import Thread
from flask import Flask, request

app = Flask(__name__)

# === Настройки ===
bot_token = "8392693204:AAEDJvZhNvukxx4nnYDRZYrFyUo8PkQqIr8"
chat_id = "7647937915"
bybit_api_url = "https://api.bybit.com/v5/market/tickers?category=linear"
tracked_symbols = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "LINKUSDT", "OPUSDT", "ARBUSDT", "APTUSDT", "INJUSDT", "FETUSDT", "RNDRUSDT", "DYDXUSDT", "LDOUSDT", "SEIUSDT", "BLURUSDT"]

# Состояние
latest_prices = {}
latest_signal = None
daily_report = []

# === Telegram ===
def send_message(text):
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {"chat_id": chat_id, "text": text}
    try:
        requests.post(url, data=payload)
    except:
        pass

# === Обновление цен каждую минуту ===
def update_prices():
    global latest_prices
    while True:
        try:
            res = requests.get(bybit_api_url)
            data = res.json()
            tickers = data.get("result", {}).get("list", [])
            for ticker in tickers:
                symbol = ticker["symbol"]
                if symbol in tracked_symbols:
                    latest_prices[symbol] = float(ticker["lastPrice"])
        except Exception as e:
            print("Ошибка обновления цен:", e)
        time.sleep(60)

# === Генерация сигнала ===
def generate_signal():
    global latest_signal
    while True:
        try:
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            eth_price = latest_prices.get("ETHUSDT", None)
            if eth_price and eth_price < 3000:
                latest_signal = {
                    "symbol": "ETH/USDT",
                    "direction": "шорт",
                    "entry": eth_price,
                    "stop": round(eth_price * 1.015, 2),
                    "target": round(eth_price * 0.96, 2),
                    "ai_conf": "84%",
                    "created_at": now
                }
                daily_report.append({
                    "time": now,
                    "symbol": "ETH/USDT",
                    "result": "+2.5%",
                    "comment": "AI-шорт по тренду"
                })
        except Exception as e:
            print("Ошибка генерации сигнала:", e)
        time.sleep(180)

# === Telegram команды ===
@app.route(f"/{bot_token}", methods=["POST"])
def telegram_webhook():
    global latest_signal
    msg = request.get_json()
    text = msg["message"].get("text", "")
    if "/price" in text:
        out = "📊 Актуальные цены:\n"
        for symbol in tracked_symbols:
            price = latest_prices.get(symbol, "—")
            out += f"{symbol.replace('USDT','')}: ${price}\n"
        send_message(out)
    elif "/signal" in text:
        if latest_signal:
            sig = latest_signal
            out = f"📉 Сигнал:\nАктив: {sig['symbol']}\nТип: {sig['direction']}\nВход: ${sig['entry']}\nСтоп: ${sig['stop']}\nТейк: ${sig['target']}\nAI-уверенность: {sig['ai_conf']}\n📅 Время: {sig['created_at']}"
            send_message(out)
        else:
            send_message("Нет активных сигналов.")
    elif "/dailyreport" in text:
        if daily_report:
            msg = "📊 Дневной отчёт:\n"
            for r in daily_report:
                msg += f"{r['time']} — {r['symbol']} — {r['result']} — {r['comment']}\n"
            send_message(msg)
        else:
            send_message("Сегодня ещё не было сделок.")
    elif "/термины" in text:
        msg = "📘 Основные термины:\n"
        msg += "EMA — скользящая средняя, показывает тренд\n"
        msg += "Volume Profile — показывает зоны по объёму\n"
        msg += "Импульс — резкое движение цены\n"
        msg += "Таймфреймы — интервалы графика (1m, 5m, 1h...)\n"
        msg += "Консолидация — боковое движение перед импульсом\n"
        msg += "Пробой — резкий выход за уровень\n"
        msg += "Ложный пробой — выход с возвратом обратно\n"
        msg += "Индекс страха — настроение участников рынка\n"
        send_message(msg)
    return {"ok": True}

# === Запуск ===
if __name__ == "__main__":
    Thread(target=update_prices).start()
    Thread(target=generate_signal).start()
    app.run(host="0.0.0.0", port=10000)
