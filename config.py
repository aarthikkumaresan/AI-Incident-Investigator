SERVICES = {
    "orders": {"port": 8001, "depends_on": ["inventory", "payments"]},
    "inventory": {"port": 8002, "depends_on": []},
    "payments": {"port": 8003, "depends_on": []},
}
for s in SERVICES.values():
    s["url"] = f"http://127.0.0.1:{s['port']}"
FAULTS = ["crash", "slow_db", "bad_deploy"]
SLOW_DB_MS = 200
