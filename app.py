from flask import Flask, render_template, jsonify, request
import threading, time, requests, sqlite3, math
from datetime import datetime

app = Flask(__name__, static_folder='static', template_folder='templates')

# CONFIG
BYBIT_URL = "https://api.bybit.com/v5/market/tickers?category=spot&symbol=BTCUSDT"
POLL_INTERVAL = 5  # segundos
DEFAULT_TARGET = 108000.0

# DB (simple SQLite persistence)
DB_PATH = 'history.db'
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
cur = conn.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS history (
    ts INTEGER PRIMARY KEY,
    price REAL
)
""")
conn.commit()

# estado em memória (para respostas rápidas)
state = {
    "price": None,
    "target": DEFAULT_TARGET
}

def insert_price(ts_int, price):
    try:
        cur.execute("INSERT OR REPLACE INTO history (ts, price) VALUES (?,?)", (ts_int, price))
        conn.commit()
    except Exception as e:
        print('DB insert error:', e)

def fetch_price_loop():
    while True:
        try:
            r = requests.get(BYBIT_URL, timeout=5)
            data = r.json()
            price = float(data["result"]["list"][0]["lastPrice"])
            state["price"] = price
            ts_int = int(time.time())
            insert_price(ts_int, price)
        except Exception as e:
            # não interromper loop por erro de rede
            print("Erro fetch price:", e)
        time.sleep(POLL_INTERVAL)


@app.route("/")
def index():
    return render_template("index.html", target=state["target"])


@app.route("/api/price")
def api_price():
    # retorna preço atual e target, com timestamp formatado dd/mm HH:MM
    if state["price"] is None:
        return jsonify({"ok": False, "msg": "preço indisponível"}), 503
    now = datetime.now().strftime("%d/%m %H:%M")
    return jsonify({
        "ok": True,
        "price": state["price"],
        "price_text": "${:,.2f}".format(state["price"]),
        "time": now,
        "target": state["target"]
    })


def parse_period(period_str: str):
    # supports formats like '30m', '1h', '24h', '7d', '30d'
    if not period_str:
        return 3600  # default 1h
    try:
        unit = period_str[-1]
        val = int(period_str[:-1])
        if unit == 'm':
            return val * 60
        if unit == 'h':
            return val * 3600
        if unit == 'd':
            return val * 86400
    except Exception:
        return 3600


def parse_interval(interval_str: str):
    # supports formats like '1m','5m','1h','4h','1d'
    if not interval_str:
        return 60
    try:
        unit = interval_str[-1]
        val = int(interval_str[:-1])
        if unit == 'm':
            return val * 60
        if unit == 'h':
            return val * 3600
        if unit == 'd':
            return val * 86400
    except Exception:
        return 60


@app.route("/api/history")
def api_history():
    # query param 'period' e.g. 30m, 1h, 24h, 7d, 30d (30d = 1 month)
    period = request.args.get('period', '30m')
    seconds = parse_period(period)
    now = int(time.time())
    since = now - seconds

    cur.execute("SELECT ts, price FROM history WHERE ts >= ? ORDER BY ts ASC", (since,))
    rows = cur.fetchall()

    # check if client asked for candles
    fmt = request.args.get('format')
    if fmt == 'candles':
        # interval param, default 1h
        interval = request.args.get('interval', '1h')
        bucket = parse_interval(interval)
        # aggregate rows into buckets
        buckets = {}
        for ts, price in rows:
            b = (ts // bucket) * bucket
            if b not in buckets:
                buckets[b] = { 'open': price, 'high': price, 'low': price, 'close': price, 'first_ts': ts, 'last_ts': ts }
            else:
                entry = buckets[b]
                entry['high'] = max(entry['high'], price)
                entry['low'] = min(entry['low'], price)
                # update close and last_ts
                if ts >= entry['last_ts']:
                    entry['close'] = price
                    entry['last_ts'] = ts
                # ensure open is earliest
                if ts < entry['first_ts']:
                    entry['open'] = price
                    entry['first_ts'] = ts
        # sort buckets by timestamp
        items = sorted(buckets.items(), key=lambda x: x[0])
        # format for financial chart: array of {t: timestamp*1000, o,h,l,c}
        data = []
        for b, v in items:
            data.append({ 't': b * 1000, 'o': v['open'], 'h': v['high'], 'l': v['low'], 'c': v['close'] })
        return jsonify({ 'candles': data })

    # otherwise return timeseries (line)
    # if too many points, downsample to max_points
    max_points = 1200
    n = len(rows)
    if n == 0:
        return jsonify({"labels": [], "values": []})
    step = max(1, math.ceil(n / max_points))
    sampled = [rows[i] for i in range(0, n, step)]

    labels = [datetime.fromtimestamp(r[0]).strftime('%Y-%m-%d %H:%M') for r in sampled]
    values = [r[1] for r in sampled]
    return jsonify({"labels": labels, "values": values})


@app.route("/api/set_target", methods=["POST"])
def api_set_target():
    body = request.json
    try:
        new_target = float(body.get("target"))
    except Exception:
        return jsonify({"ok": False, "msg": "target inválido"}), 400
    state["target"] = new_target
    return jsonify({"ok": True, "target": state["target"]})


if __name__ == "__main__":
    # start background fetch thread
    t = threading.Thread(target=fetch_price_loop, daemon=True)
    t.start()
    app.run(host="0.0.0.0", port=5000, debug=False)
