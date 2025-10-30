from flask import Flask, render_template, jsonify, request
import threading, time, requests
from datetime import datetime

app = Flask(__name__, static_folder='static', template_folder='templates')

# CONFIG
BYBIT_URL = "https://api.bybit.com/v5/market/tickers?category=spot&symbol=BTCUSDT"
POLL_INTERVAL = 5  # segundos
HISTORY_MAX = 360  # quantos pontos manter (ex: 360 * 5s = 30 minutos)
DEFAULT_TARGET = 108000.0

# estado in-memory
state = {
    "price": None,
    "history": [],  # lista de tuples (timestamp_iso, price_float)
    "target": DEFAULT_TARGET
}

def fetch_price_loop():
    while True:
        try:
            r = requests.get(BYBIT_URL, timeout=5)
            data = r.json()
            price = float(data["result"]["list"][0]["lastPrice"])
            state["price"] = price
            ts = datetime.utcnow().isoformat()
            state["history"].append((ts, price))
            if len(state["history"]) > HISTORY_MAX:
                state["history"].pop(0)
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

@app.route("/api/history")
def api_history():
    # devolve arrays para gráfico
    labels = [datetime.fromisoformat(t).strftime("%H:%M:%S") for t, _ in state["history"]]
    values = [p for _, p in state["history"]]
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
