from flask import Flask, request, jsonify
import threading

app = Flask(__name__)

lock = threading.Lock()
store = {}


@app.route("/log", methods=["POST"])
def log_transaction():
    data = request.get_json()
    with lock:
        store[data["transaction_id"]] = data
    print(f"[LOG] {data}")
    return jsonify({"status": "ok"})


@app.route("/logs/<user_id>", methods=["GET"])
def get_user_logs(user_id):
    with lock:
        txns = [t for t in store.values() if t["user_id"] == user_id]
    return jsonify({"transactions": txns})


@app.route("/logs", methods=["GET"])
def get_all_logs():
    with lock:
        snapshot = dict(store)
    return jsonify({"transactions": snapshot})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8081)
