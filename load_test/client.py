import requests
import threading
import time
import sys

FACADE_URL = "http://localhost:8080"

def run_client(user_id, num_transactions, amount=1.0):
    for _ in range(num_transactions):
        resp = requests.post(
            f"{FACADE_URL}/transaction",
            json={"user_id": user_id, "amount": amount},
        )
        resp.raise_for_status()


def scenario_1():
    """10 clients sends 10K, each balance = 10k"""
    NUM_CLIENTS = 10
    TXN_PER_CLIENT = 10_000

    requests.post(f"{FACADE_URL}/stats/reset")
    threads = []

    start = time.perf_counter()
    for i in range(NUM_CLIENTS):
        t = threading.Thread(
            target=run_client,
            args=(f"user_{i}", TXN_PER_CLIENT, 1.0),
        )
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    elapsed = time.perf_counter() - start
    total_txns = NUM_CLIENTS * TXN_PER_CLIENT
    rps = total_txns / elapsed

    print(f"  Time: {elapsed:.2f}s")
    print(f"  Total transactions: {total_txns}")
    print(f"  Throughput: {rps:.0f} req/s")

    resp = requests.get(f"{FACADE_URL}/accounts")
    accounts = resp.json()["accounts"]
    all_ok = True
    for i in range(NUM_CLIENTS):
        uid = f"user_{i}"
        balance = accounts.get(uid, 0)
        expected = TXN_PER_CLIENT
        status = "OK" if balance == expected else "FAIL"
        if balance != expected:
            all_ok = False
        print(f"  {uid}: balance={balance}, expected={expected} [{status}]")

    print(f"  Correctness: {'PASSED' if all_ok else 'FAILED'}")

    stats = requests.get(f"{FACADE_URL}/stats").json()
    print(f"  Service timing stats: {stats}")

def scenario_2():
    """10 clients each sends 10K transactions, shared balance = 100k"""
    NUM_CLIENTS = 10
    TXN_PER_CLIENT = 10_000
    SHARED_USER = "shared_user"

    requests.post(f"{FACADE_URL}/stats/reset")
    threads = []

    start = time.perf_counter()
    for i in range(NUM_CLIENTS):
        t = threading.Thread(
            target=run_client,
            args=(SHARED_USER, TXN_PER_CLIENT, 1.0),
        )
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    elapsed = time.perf_counter() - start
    total_txns = NUM_CLIENTS * TXN_PER_CLIENT
    rps = total_txns / elapsed

    print(f"  Time: {elapsed:.2f}s")
    print(f"  Total transactions: {total_txns}")
    print(f"  Throughput: {rps:.0f} req/s")

    resp = requests.get(f"{FACADE_URL}/user/{SHARED_USER}")
    data = resp.json()
    balance = data["balance"]
    expected = NUM_CLIENTS * TXN_PER_CLIENT
    status = "OK" if balance == expected else "FAIL"
    print(f"  {SHARED_USER}: balance={balance}, expected={expected} [{status}]")
    print(f"  Correctness: {'PASSED' if balance == expected else 'FAILED'}")

    stats = requests.get(f"{FACADE_URL}/stats").json()
    print(f"  Service timing stats: {stats}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python client.py [1|2|all]")
        sys.exit(1)

    arg = sys.argv[1]
    if arg == "1":
        scenario_1()
    elif arg == "2":
        scenario_2()
    elif arg == "all":
        scenario_1()
        scenario_2()
    else:
        print("Usage: python client.py [1|2|all]")
