from flask import Flask, request, jsonify
import threading

app = Flask(__name__)

lock = threading.Lock()
balances = {}

@app.route("/update", methods=["POST"])
def update_balance():
    data = request.get_json()
    user_id = data["user_id"]
    amount = data["amount"]

    with lock:
        balances[user_id] = balances.get(user_id, 0.0) + amount
        new_balance = balances[user_id]

    return jsonify({"user_id": user_id, "balance": new_balance})


@app.route("/balance/<user_id>", methods=["GET"])
def get_balance(user_id):
    with lock:
        balance = balances.get(user_id, 0.0)
    return jsonify({"user_id": user_id, "balance": balance})


@app.route("/balances", methods=["GET"])
def get_all_balances():
    with lock:
        snapshot = dict(balances)
    return jsonify({"accounts": snapshot})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8082)
