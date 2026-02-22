from flask import Flask, request, jsonify
import requests
import time
import threading
import itertools
from concurrent.futures import ThreadPoolExecutor

app = Flask(__name__)

LOGGING_URL = "http://logging-service:8081"
COUNTER_URL = "http://counter-service:8082"

stats_lock = threading.Lock()
stats = {"logging_ms": 0.0, "counter_ms": 0.0, "calls": 0}
_id_counter = itertools.count()
_executor = ThreadPoolExecutor(max_workers=50)


@app.route("/transaction", methods=["POST"])
def create_transaction():
    data = request.get_json()
    user_id = data["user_id"]
    amount = data["amount"]
    txn_id = f"{time.time_ns()}-{next(_id_counter)}"
    payload = {"transaction_id": txn_id, "user_id": user_id, "amount": amount}

    t_log = time.perf_counter()
    f_log = _executor.submit(lambda: requests.post(f"{LOGGING_URL}/log", json=payload))

    t_cnt = time.perf_counter()
    f_cnt = _executor.submit(lambda: requests.post(f"{COUNTER_URL}/update", json=payload))

    f_log.result()
    log_ms = (time.perf_counter() - t_log) * 1000

    balance = f_cnt.result().json()["balance"]
    cnt_ms = (time.perf_counter() - t_cnt) * 1000

    with stats_lock:
        stats["logging_ms"] += log_ms
        stats["counter_ms"] += cnt_ms
        stats["calls"] += 1

    return jsonify({"transaction_id": txn_id, "balance": balance})


@app.route("/user/<user_id>", methods=["GET"])
def get_user(user_id):
    t0 = time.perf_counter()
    balance_resp = requests.get(f"{COUNTER_URL}/balance/{user_id}")
    cnt_ms = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    logs_resp = requests.get(f"{LOGGING_URL}/logs/{user_id}")
    log_ms = (time.perf_counter() - t0) * 1000

    with stats_lock:
        stats["logging_ms"] += log_ms
        stats["counter_ms"] += cnt_ms
        stats["calls"] += 1

    return jsonify({
        "user_id": user_id,
        "balance": balance_resp.json()["balance"],
        "transactions": logs_resp.json()["transactions"],
    })


@app.route("/accounts", methods=["GET"])
def get_accounts():
    t0 = time.perf_counter()
    resp = requests.get(f"{COUNTER_URL}/balances")
    cnt_ms = (time.perf_counter() - t0) * 1000

    with stats_lock:
        stats["counter_ms"] += cnt_ms
        stats["calls"] += 1

    return jsonify(resp.json())


@app.route("/stats", methods=["GET"])
def get_stats():
    with stats_lock:
        s = dict(stats)
    if s["calls"] > 0:
        s["avg_logging_ms"] = s["logging_ms"] / s["calls"]
        s["avg_counter_ms"] = s["counter_ms"] / s["calls"]
    return jsonify(s)


@app.route("/stats/reset", methods=["POST"])
def reset_stats():
    with stats_lock:
        stats["logging_ms"] = 0.0
        stats["counter_ms"] = 0.0
        stats["calls"] = 0
    return jsonify({"status": "reset"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
