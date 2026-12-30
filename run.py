"""python run.py demo  |  python run.py evaluate"""
import asyncio, random, subprocess, sys, time
import httpx
from config import SERVICES, FAULTS
from investigator import collect, diagnose, explain

def inject(service, fault):
    httpx.post(f"{SERVICES[service]['url']}/chaos/{fault}", trust_env=False).raise_for_status()

def start_services():
    procs = [subprocess.Popen([sys.executable, "service.py", n]) for n in SERVICES]
    for n in SERVICES:
        for _ in range(100):
            try:
                inject(n, "reset"); break
            except httpx.HTTPError:
                time.sleep(0.1)
        else:
            for p in procs: p.terminate()
            sys.exit(f"{n} did not start. Is its port already in use?")
    return procs

def demo():
    service, fault = random.choice(list(SERVICES)), random.choice(FAULTS)
    inject(service, fault)
    print("A random failure was planted. Investigating...\n")
    report = asyncio.run(collect())
    report = diagnose(report)
    if not report:
        return print("No incident found.")
    for k, v in report.items():
        print(f"{k:>9}: {v}")
    summary = asyncio.run(explain(report))
    if summary:
        print("\nAI summary:", summary)
    if input("\nApply the simulated fix? (y/n) ").lower() == "y":
        inject(report["service"], "reset")
        print("Healthy again." if diagnose(asyncio.run(collect())) is None else "Still failing.")
    print(f"(Planted: {fault} in {service})")

def evaluate(trials=30):
    random.seed(42)
    cases = [(s, f) for s in SERVICES for f in FAULTS]
    cases = (cases * 4)[:trials]
    random.shuffle(cases)
    correct, times = 0, []
    for service, fault in cases:
        for n in SERVICES: inject(n, "reset")
        inject(service, fault)
        start = time.perf_counter()
        r = diagnose(asyncio.run(collect()))
        times.append(time.perf_counter() - start)
        correct += bool(r) and (r["service"], r["cause"]) == (service, fault)
    print(f"Correct: {correct}/{trials}")
    print(f"Average diagnosis time: {sum(times)/len(times):.2f}s")

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "demo"
    procs = start_services()
    try:
        evaluate() if mode == "evaluate" else demo()
    finally:
        for p in procs: p.terminate()
